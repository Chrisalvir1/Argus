//! Guard v1. Without an initialized database, only comparisons are available.
#![forbid(unsafe_code)]
mod controller;
use argus_domain::correlate;
use controller::Controller;
use rustls::pki_types::{CertificateDer, PrivateKeyDer, pem::PemObject};
use rustls::{
    RootCertStore, ServerConfig, ServerConnection, StreamOwned, server::WebPkiClientVerifier,
};
use std::{
    env,
    error::Error,
    io::{Read, Write},
    net::{TcpListener, TcpStream},
    sync::Arc,
    time::Duration,
};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

// One bounded frame per authenticated connection. Integers are big endian.
fn reply(frame: &[u8; 18]) -> Result<String> {
    match frame[0] {
        0 if frame[1..].iter().all(|b| *b == 0) => Ok("guard-v1 shadow-only\n".into()),
        1 if frame[17] <= 1 => {
            let age = i64::from_be_bytes(frame[1..9].try_into()?);
            let window = i64::from_be_bytes(frame[9..17].try_into()?);
            if window < 0 {
                return Err("invalid window".into());
            }
            Ok(format!("{:?}\n", correlate(age, window, frame[17] == 1)))
        }
        _ => Err("unsupported frame".into()),
    }
}

fn serve(
    socket: TcpStream,
    config: Arc<ServerConfig>,
    controller: &mut Option<Controller>,
) -> Result<()> {
    let timeout = Some(Duration::from_secs(3));
    socket.set_read_timeout(timeout)?;
    socket.set_write_timeout(timeout)?;
    let mut tls = StreamOwned::new(ServerConnection::new(config)?, socket);
    let mut frame = [0; 18];
    tls.read_exact(&mut frame[..1])?;
    let response = if frame[0] == 2 {
        tls.read_exact(&mut frame[1..3])?;
        let size = u16::from_be_bytes([frame[1], frame[2]]) as usize;
        if size > 1024 {
            return Err("invalid length".into());
        }
        let mut payload = vec![0; size];
        tls.read_exact(&mut payload)?;
        let peer = tls
            .conn
            .peer_certificates()
            .and_then(|chain| chain.first())
            .ok_or("missing client certificate")?;
        let controller = controller.as_mut().ok_or("shadow only")?;
        controller
            .handle(peer, serde_json::from_slice(&payload)?)
            .unwrap_or_else(|_| "{\"error\":\"rejected\"}\n".into())
    } else {
        tls.read_exact(&mut frame[1..])?;
        reply(&frame)?
    };
    tls.write_all(response.as_bytes())?;
    tls.conn.send_close_notify();
    tls.flush()?;
    Ok(())
}

fn main() -> Result<()> {
    if env::args().nth(1).as_deref() == Some("init") {
        return Controller::initialize(&env::var("GUARD_DB")?);
    }
    let mut controller = Controller::load()?;
    let mut roots = RootCertStore::empty();
    for cert in CertificateDer::pem_file_iter(env::var("GUARD_CLIENT_CA")?)? {
        roots.add(cert?)?;
    }
    let provider = Arc::new(rustls::crypto::ring::default_provider());
    let verifier =
        WebPkiClientVerifier::builder_with_provider(Arc::new(roots), provider.clone()).build()?;
    let chain = CertificateDer::pem_file_iter(env::var("GUARD_CERT")?)?
        .collect::<std::result::Result<Vec<_>, _>>()?;
    let key = PrivateKeyDer::from_pem_file(env::var("GUARD_KEY")?)?;
    let config = Arc::new(
        ServerConfig::builder_with_provider(provider)
            .with_protocol_versions(&[&rustls::version::TLS13])?
            .with_client_cert_verifier(verifier)
            .with_single_cert(chain, key)?,
    );
    let listener = TcpListener::bind(env::var("GUARD_BIND")?)?;
    eprintln!("Guard listening on {}", listener.local_addr()?);
    for socket in listener.incoming().flatten() {
        if serve(socket, config.clone(), &mut controller).is_err() {
            eprintln!("Guard rejected connection or frame");
        }
    }
    Ok(())
}

#[test]
fn rejects_unknown_operations() {
    assert!(reply(&[2; 18]).is_err());
    assert_eq!(reply(&[0; 18]).unwrap(), "guard-v1 shadow-only\n");
}
