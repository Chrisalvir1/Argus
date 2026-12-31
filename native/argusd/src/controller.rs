use super::{CertificateDer, PemObject, Result};
use argus_domain::State;
use rusqlite::{Connection, TransactionBehavior, params};
use serde_json::{Value, json};
use std::{env, path::Path, time::Instant};

pub struct Controller {
    db: Connection,
    heartbeat: Option<Instant>,
    observer: CertificateDer<'static>,
    operator: CertificateDer<'static>,
    sensor: CertificateDer<'static>,
}

impl Controller {
    pub fn load() -> Result<Option<Self>> {
        let Some(path) = env::var_os("GUARD_DB") else {
            return Ok(None);
        };
        let operator = CertificateDer::from_pem_file(env::var("GUARD_OPERATOR_CERT")?)?;
        let sensor = CertificateDer::from_pem_file(env::var("GUARD_SENSOR_CERT")?)?;
        let observer = CertificateDer::from_pem_file(env::var("GUARD_OBSERVER_CERT")?)?;
        if operator == sensor || operator == observer || sensor == observer {
            return Err("roles must use distinct certificates".into());
        }
        if !Path::new(&path).is_file() {
            return Err("initialize the Guard database offline first".into());
        }
        let db = Connection::open_with_flags(path, rusqlite::OpenFlags::SQLITE_OPEN_READ_WRITE)?;
        db.query_row("SELECT revision FROM state WHERE id=1", [], |r| {
            r.get::<_, i64>(0)
        })?;
        Ok(Some(Self {
            db,
            heartbeat: None,
            observer,
            operator,
            sensor,
        }))
    }

    pub fn initialize(path: &str) -> Result<()> {
        use std::os::unix::fs::OpenOptionsExt;
        std::fs::OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o600)
            .open(path)?;
        Connection::open(path)?.execute_batch("BEGIN IMMEDIATE;
            CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1),revision INTEGER NOT NULL,mode INTEGER NOT NULL,sos INTEGER NOT NULL,triggered INTEGER NOT NULL,opened INTEGER NOT NULL,waiting INTEGER NOT NULL);
            INSERT INTO state VALUES(1,0,0,0,0,1,0);
            CREATE TABLE sensor_sequence(id INTEGER PRIMARY KEY CHECK(id=1), last INTEGER NOT NULL);
            INSERT INTO sensor_sequence VALUES(1,0);
            CREATE TABLE events(revision INTEGER PRIMARY KEY, recorded INTEGER DEFAULT(unixepoch()),role TEXT NOT NULL,action TEXT NOT NULL,actor TEXT NOT NULL,result TEXT NOT NULL);
            COMMIT;")?;
        Ok(())
    }

    pub fn handle(&mut self, peer: &CertificateDer<'_>, msg: Value) -> Result<String> {
        let action = msg["action"].as_str().ok_or("missing action")?;
        let tx = self
            .db
            .transaction_with_behavior(TransactionBehavior::Immediate)?;
        let (mut rev, mut state) = tx.query_row(
            "SELECT revision,mode,sos,triggered,opened,waiting FROM state WHERE id=1",
            [],
            |row| {
                Ok((
                    row.get::<_, i64>(0)?,
                    State {
                        mode: row.get(1)?,
                        sos: row.get(2)?,
                        triggered: row.get(3)?,
                        open: row.get(4)?,
                        waiting: row.get(5)?,
                    },
                ))
            },
        )?;
        let role = if peer == &self.operator {
            "operator"
        } else if peer == &self.sensor {
            "sensor"
        } else if peer == &self.observer {
            "observer"
        } else {
            return Err("unknown peer".into());
        };
        let mut connected = self.heartbeat.is_some_and(|t| t.elapsed().as_secs() < 15);
        let sample = matches!(action, "open" | "closed");
        let refresh =
            sample && state.open == (action == "open") && (state.waiting == 0 || state.open);
        if matches!(action, "home" | "away" | "night") && !connected {
            return Err("sensor unavailable".into());
        }
        let actor = msg["actor"].as_str().unwrap_or(role);
        if actor.len() > 80 || actor.chars().any(char::is_control) {
            return Err("bad actor".into());
        }
        if action != "status" {
            let needed = if matches!(action, "open" | "closed") {
                "sensor"
            } else {
                "operator"
            };
            if role != needed || msg["revision"].as_i64() != Some(rev) {
                return Err("rejected".into());
            }
        }
        let mut last_sequence = if role == "sensor" {
            Some(
                tx.query_row("SELECT last FROM sensor_sequence WHERE id=1", [], |row| {
                    row.get::<_, i64>(0)
                })?,
            )
        } else {
            None
        };
        if sample {
            let sequence = msg["sequence"]
                .as_i64()
                .filter(|value| *value > 0)
                .ok_or("missing sensor sequence")?;
            let changed = tx.execute(
                "UPDATE sensor_sequence SET last=?1 WHERE id=1 AND last<?1",
                [sequence],
            )?;
            if changed != 1 {
                return Err("stale sensor sample".into());
            }
            last_sequence = Some(sequence);
            connected = true;
        }
        if action != "status" && !refresh {
            state = state.transition(action).ok_or("invalid transition")?;
            rev = rev.checked_add(1).ok_or("revision limit")?;
            tx.execute("UPDATE state SET revision=?,mode=?,sos=?,triggered=?,opened=?,waiting=? WHERE id=1",params![rev,state.mode,state.sos,state.triggered,state.open,state.waiting])?;
        }
        let mut result = json!({
            "v": 1,
            "connected": connected,
            "revision": rev,
            "mode": state.mode,
            "sos": state.sos,
            "triggered": state.triggered,
            "open": state.open,
            "waiting": state.waiting
        });
        if let Some(sequence) = last_sequence {
            result["sensor_sequence"] = sequence.into();
        }
        let result = result.to_string();
        if action != "status" && !refresh {
            tx.execute(
                "INSERT INTO events(revision,role,action,actor,result) VALUES(?,?,?,?,?)",
                params![rev, role, action, actor, result],
            )?;
        }
        tx.commit()?;
        if sample {
            self.heartbeat = Some(Instant::now());
        }
        Ok(result + "\n")
    }
}
