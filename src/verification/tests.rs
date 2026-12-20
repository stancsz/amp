use super::Check;
use serde::Deserialize;
use serde_json::json;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    runner: String,
    exit_code: i32,
    output: String,
    #[serde(default)]
    single_suite: bool,
    #[serde(default, deserialize_with = "test_names")]
    expected_tests: Vec<String>,
}

fn test_names<'de, D: serde::Deserializer<'de>>(d: D) -> Result<Vec<String>, D::Error> {
    let names = Vec::<String>::deserialize(d)?;
    if names.is_empty() {
        return Err(serde::de::Error::custom("empty test selection"));
    }
    Ok(names)
}

// Exact verbose pass lines only. Do not treat a count or substring as identity.
fn selected(r: &Request, count: u64) -> bool {
    if r.expected_tests.is_empty() {
        return true;
    }
    let mut passes = Vec::new();
    for line in r.output.lines().map(str::trim) {
        if let Some(name) = line.strip_suffix(" ... ok") {
            let name = if r.runner == "cargo" {
                let Some(id) = name.strip_prefix("test ") else {
                    continue;
                };
                id
            } else {
                name
            };
            passes.push(name);
        }
    }
    passes.len() as u64 == count
        && r.expected_tests
            .iter()
            .all(|id| passes.contains(&id.as_str()))
}

fn cargo(text: &str) -> Option<u64> {
    let mut summaries = text
        .lines()
        .map(str::trim)
        .filter(|l| l.starts_with("test result:"))
        .peekable();
    summaries.peek()?;
    summaries.try_fold(0u64, |total, line| {
        let mut fields = line.strip_prefix("test result: ok. ")?.split("; ");
        let passed = fields
            .next()?
            .strip_suffix(" passed")?
            .parse::<u32>()
            .ok()?;
        if fields.next()? != "0 failed" {
            return None;
        }
        for label in [" ignored", " measured", " filtered out"] {
            fields.next()?.strip_suffix(label)?.parse::<u32>().ok()?;
        }
        if let Some(duration) = fields.next() {
            seconds(duration.strip_prefix("finished in ")?)?;
        }
        if fields.next().is_some() {
            return None;
        }
        total.checked_add(u64::from(passed))
    })
}
fn seconds(s: &str) -> Option<()> {
    let n = s.strip_suffix('s')?.parse::<f64>().ok()?;
    (n.is_finite() && n >= 0.).then_some(())
}
fn unittest(text: &str) -> Option<u64> {
    let mut lines = text.lines().map(str::trim).filter(|l| !l.is_empty());
    let mut count = None;
    while let Some(line) = lines.next() {
        if line.starts_with("FAILED") {
            return None;
        }
        if let Some(summary) = line.strip_prefix("Ran ") {
            if count.is_some() {
                return None;
            }
            let (n, rest) = summary.split_once(' ')?;
            let n = n.parse::<u32>().ok()?;
            seconds(rest.strip_prefix(if n == 1 { "test in " } else { "tests in " })?)?;
            let status = lines.next()?;
            let skipped = if status == "OK" {
                0
            } else {
                status
                    .strip_prefix("OK (skipped=")?
                    .strip_suffix(')')?
                    .parse::<u32>()
                    .ok()?
            };
            count = Some(u64::from(n.checked_sub(skipped)?));
        }
    }
    count
}
pub(super) fn check(data: &[u8]) -> Check {
    let r: Request = serde_json::from_slice(data).map_err(|_| "invalid_request")?;
    if r.expected_tests
        .iter()
        .any(|s| s.trim().is_empty() || s.chars().any(char::is_control))
    {
        return Err("invalid_expectation");
    }
    let count = match r.runner.as_str() {
        "cargo" => cargo(&r.output),
        "unittest" => unittest(&r.output),
        _ => return Err("unsupported_runner"),
    };
    let reason = match (r.exit_code, count) {
        (0, Some(_))
            if r.single_suite
                && r.runner == "cargo"
                && r.output
                    .lines()
                    .filter(|line| line.trim_start().starts_with("test result:"))
                    .nth(1)
                    .is_some() =>
        {
            "multiple_suites"
        }
        (0, Some(0)) => "no_tests_executed",
        (0, None) => "invalid_or_failed_summary",
        (0, Some(n)) if !selected(&r, n) => "expected_tests_missing",
        (0, Some(_)) => "tests_passed",
        _ => "runner_failed",
    };
    Ok(json!({
        "status": if reason == "tests_passed" { "verified" } else { "failed" },
        "reason": reason,
        "passed": count,
        "exit_code": r.exit_code,
    }))
}

#[cfg(test)]
mod checks {
    use super::*;
    #[test]
    fn cargo_suites() {
        let pass = "test result: ok. 2 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out; finished in 0.01s";
        assert_eq!(cargo(&format!("{pass}\n{pass}")), Some(4));
        assert_eq!(cargo(&pass.replace("2 passed", "0 passed")), Some(0));
        assert_eq!(cargo(&format!("{pass}\ntest result: FAILED.")), None);
        assert_eq!(cargo("test result: ok. 1 passed"), None);
    }
    #[test]
    fn python_suites() {
        assert_eq!(unittest("Ran 2 tests in 0.001s\n\nOK (skipped=1)"), Some(1));
        assert_eq!(unittest("Ran 1 test in 0.001s\nOK (skipped=1)"), Some(0));
        assert_eq!(unittest("Ran 1 test in 0.001s\nFAILED (errors=1)"), None);
        assert_eq!(unittest("OK"), None);
    }
}
