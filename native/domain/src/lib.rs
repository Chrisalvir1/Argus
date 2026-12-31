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
