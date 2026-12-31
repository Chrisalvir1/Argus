use argus_domain::{Decision, correlate};
use pyo3::prelude::*;

#[pyfunction]
fn compare_v1(elapsed_us: i64, window_us: i64, seen: bool) -> &'static str {
    match correlate(elapsed_us, window_us, seen) {
        Decision::New => "new",
        Decision::Duplicate => "duplicate",
        Decision::Append => "append",
    }
}

#[pymodule]
fn argus_shadow(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(wait_v1, module)?)?;
    module.add_function(wrap_pyfunction!(zone_v1, module)?)?;
    module.add_function(wrap_pyfunction!(active_v1, module)?)?;
    module.add_function(wrap_pyfunction!(bypass_v1, module)?)?;
    module.add_function(wrap_pyfunction!(verify_pin_v1, module)?)?;
    module.add_function(wrap_pyfunction!(mode_change_v1, module)?)?;
    module.add_function(wrap_pyfunction!(automation_allowed_v1, module)?)?;
    module.add_function(wrap_pyfunction!(compare_v1, module)?)
}

#[pyfunction]
fn wait_v1(blocked: bool, waiting: bool, elapsed: bool) -> (bool, &'static str) {
    argus_domain::wait(blocked, waiting, elapsed)
}

#[pyfunction]
fn active_v1(domain: &str, value: &str) -> bool {
    argus_domain::active(domain, value)
}

#[pyfunction]
fn zone_v1(condition: &str, old: &str, new: &str, class: &str) -> bool {
    argus_domain::zone(condition, old, new, class)
}

#[pyfunction]
fn bypass_v1(enabled: bool, until: f64, now: f64) -> bool {
    argus_domain::bypass(enabled, until, now)
}

#[pyfunction]
fn verify_pin_v1(py: Python<'_>, pin: &[u8], salt: &[u8], expected: &[u8], legacy: bool) -> bool {
    use subtle::ConstantTimeEq;
    py.detach(|| {
        if legacy && expected.len() == 32 {
            let actual = pbkdf2::pbkdf2_hmac_array::<sha2::Sha256, 32>(pin, salt, 100_000);
            return bool::from(actual.ct_eq(expected));
        }
        if legacy || expected.len() != 64 {
            return false;
        }
        let params = scrypt::Params::new(14, 8, 1).expect("valid Argus scrypt parameters");
        let mut actual = [0; 64];
        scrypt::scrypt(pin, salt, &params, &mut actual).is_ok()
            && bool::from(actual.ct_eq(expected))
    })
}

#[pyfunction]
fn mode_change_v1(current: &str, target: &str, alarm_active: bool) -> u8 {
    argus_domain::mode_change(current, target, alarm_active)
}

#[pyfunction]
fn automation_allowed_v1(domain: &str, service: &str) -> bool {
    argus_domain::automation_allowed(domain, service)
}
