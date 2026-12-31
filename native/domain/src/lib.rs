#![forbid(unsafe_code)]

#[derive(Debug, PartialEq)]
pub enum Decision {
    New,
    Duplicate,
    Append,
}

pub fn correlate(elapsed_us: i64, window_us: i64, seen: bool) -> Decision {
    if elapsed_us < 0 || elapsed_us > window_us {
        Decision::New
    } else if seen {
        Decision::Duplicate
    } else {
        Decision::Append
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn boundary() {
        assert_eq!(correlate(-1, 60, true), Decision::New);
        assert_eq!(correlate(60, 60, true), Decision::Duplicate);
        assert_eq!(correlate(60, 60, false), Decision::Append);
        assert_eq!(correlate(61, 60, false), Decision::New);
    }
}

pub fn wait(blocked: bool, waiting: bool, elapsed: bool) -> (bool, &'static str) {
    match (blocked, waiting, elapsed) {
        (true, _, _) => (false, "blocking_sensors"),
        (_, true, _) => (true, "sensors_cleared"),
        (_, _, true) => (true, "delay_elapsed"),
        _ => (false, "arming_delay"),
    }
}

pub fn active(domain: &str, value: &str) -> bool {
    match value {
        "unknown" | "unavailable" | "offline" | "none" | "" | "on" | "open" | "opening"
        | "unlocked" | "active" | "motion" | "detected" | "wet" | "problem" | "unsafe"
        | "recording" => true,
        "off" | "closed" | "closing" | "locked" | "locking" | "standby" | "safe" | "clear"
        | "cerrado" | "idle" | "inactive" => false,
        _ => matches!(domain, "lock" | "cover"),
    }
}

pub fn zone(condition: &str, old: &str, new: &str, class: &str) -> bool {
    let open = |s: &str| {
        matches!(
            s,
            "on" | "open"
                | "opening"
                | "unlocked"
                | "active"
                | "motion"
                | "detected"
                | "occupied"
                | "wet"
                | "problem"
                | "unsafe"
                | "recording"
                | "true"
                | "1"
                | "tamper"
                | "vibration"
                | "triggered"
        )
    };
    match condition {
        "close" => {
            open(old)
                && matches!(
                    new,
                    "off"
                        | "closed"
                        | "closing"
                        | "locked"
                        | "locking"
                        | "standby"
                        | "safe"
                        | "clear"
                        | "cerrado"
                        | "idle"
                        | "inactive"
                        | "false"
                        | "0"
                )
        }
        "motion" => open(new) && matches!(class, "motion" | "occupancy" | "presence" | "moving"),
        "detected" => {
            open(new)
                && (matches!(
                    class,
                    "smoke"
                        | "gas"
                        | "carbon_monoxide"
                        | "heat"
                        | "safety"
                        | "problem"
                        | "moisture"
                ) || matches!(new, "detected" | "triggered" | "problem" | "unsafe"))
        }
        _ => open(new),
    }
}

pub fn bypass(enabled: bool, until: f64, now: f64) -> bool {
    enabled && (until <= 0.0 || now < until)
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct State {
    pub mode: i64,
    pub sos: bool,
    pub triggered: bool,
    pub open: bool,
    pub waiting: i64,
}

impl State {
    pub fn transition(mut self, action: &str) -> Option<Self> {
        match action {
            "home" | "away" | "night"
                if self.mode == 0 && self.waiting == 0 && !self.triggered && !self.sos =>
            {
                let requested = match action {
                    "home" => 1,
                    "away" => 2,
                    _ => 3,
                };
                if wait(self.open, true, true).0 {
                    self.mode = requested
                } else {
                    self.waiting = requested
                }
            }
            "disarm" => {
                self.mode = 0;
                self.waiting = 0;
                self.triggered = false;
            }
            "start_sos" if !self.sos => {
                self.sos = true;
                self.waiting = 0;
            }
            "stop_sos" if self.sos => self.sos = false,
            "open" => {
                self.open = true;
                self.triggered |= self.mode != 0;
            }
            "closed" => {
                self.open = false;
                if self.waiting != 0 {
                    self.mode = self.waiting;
                    self.waiting = 0;
                }
            }
            _ => return None,
        }
        Some(self)
    }
}

#[test]
fn latches_and_separates_sos() {
    let s = State {
        mode: 0,
        sos: false,
        triggered: false,
        open: true,
        waiting: 0,
    };
    let s = s.transition("night").unwrap();
    assert_eq!(s.waiting, 3);
    let s = s
        .transition("closed")
        .unwrap()
        .transition("open")
        .unwrap()
        .transition("closed")
        .unwrap();
    assert!(s.triggered);
    assert_eq!(s.mode, 3);
    assert!(
        s.transition("start_sos")
            .unwrap()
            .transition("stop_sos")
            .unwrap()
            .triggered
    );
    assert!(
        s.transition("start_sos")
            .unwrap()
            .transition("disarm")
            .unwrap()
            .sos
    );
}

pub fn mode_change(current: &str, target: &str, alarm_active: bool) -> u8 {
    let armed = |state: &str| matches!(state, "armed_home" | "armed_away" | "armed_night");
    if !armed(target) || current == target {
        return 0;
    }
    if alarm_active || current == "triggered" {
        return 1;
    }
    if armed(current) {
        return 2;
    }
    if matches!(current, "arming" | "pending") {
        return 3;
    }
    0
}

pub fn automation_allowed(domain: &str, service: &str) -> bool {
    matches!(domain, "notify" | "light" | "switch" | "siren")
        || matches!(
            (domain.to_ascii_lowercase().as_str(), service),
            ("script", "turn_on")
                | ("automation", "trigger")
                | ("cover", "open_cover" | "close_cover")
        )
}

#[test]
fn mode_changes_and_automation_permissions() {
    assert_eq!(mode_change("triggered", "armed_night", false), 1);
    assert_eq!(mode_change("armed_home", "armed_night", false), 2);
    assert_eq!(mode_change("arming", "armed_night", false), 3);
    assert_eq!(mode_change("disarmed", "armed_night", false), 0);
    assert!(automation_allowed("light", "turn_off"));
    assert!(automation_allowed("cover", "open_cover"));
    assert!(!automation_allowed("homeassistant", "restart"));
}
