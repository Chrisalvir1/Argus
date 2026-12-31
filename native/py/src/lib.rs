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
    module.add_function(wrap_pyfunction!(compare_v1, module)?)
}
