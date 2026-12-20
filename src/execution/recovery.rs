use serde::Deserialize;
use std::{
    process::{Command, Stdio},
    thread,
    time::{Duration, Instant},
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    preflight: Vec<String>,
    broad: Vec<String>,
}

fn parse(args: &[String]) -> Option<(Plan, Duration)> {
    let (flag, path, seconds) = match args {
        [f, p] => (f, p, 60.0),
        [f, p, t, v] if t == "--timeout" => (f, p, v.parse().ok()?),
        _ => return None,
    };
    if flag != "--request" {
        return None;
    }
    let timeout = Duration::try_from_secs_f64(seconds).ok()?;
    if timeout.is_zero() {
        return None;
    }
    let plan: Plan = serde_json::from_slice(&crate::read_input(path, crate::LIMIT).ok()?).ok()?;
    if plan.preflight == plan.broad
        || [&plan.preflight, &plan.broad]
            .iter()
            .any(|cmd| cmd.is_empty() || cmd.iter().any(|s| s.is_empty() || s.contains('\0')))
    {
        return None;
    }
    Some((plan, timeout))
}

fn execute(cmd: &[String], timeout: Duration) -> u8 {
    let Ok(mut child) = Command::new(&cmd[0])
        .args(&cmd[1..])
        .stdin(Stdio::null())
        .spawn()
    else {
        return 126;
    };
    let start = Instant::now();
    loop {
        let left = timeout.saturating_sub(start.elapsed());
        let failure = match child.try_wait() {
            Ok(Some(status)) => {
                return status
                    .code()
                    .and_then(|n| u8::try_from(n).ok())
                    .unwrap_or(1);
            }
            Ok(None) if !left.is_zero() => {
                thread::sleep(left.min(Duration::from_millis(10)));
                continue;
            }
            Ok(None) => 124,
            Err(_) => 126,
        };
        let _ = child.kill();
        let _ = child.wait();
        return failure;
    }
}

pub fn run(args: &[String]) -> u8 {
    let Some((plan, timeout)) = parse(args) else {
        eprintln!("guard: invalid request or timeout");
        return 2;
    };
    for (name, cmd) in [("preflight", plan.preflight), ("broad", plan.broad)] {
        eprintln!("recovery gate: {name}");
        let code = execute(&cmd, timeout);
        if code != 0 {
            eprintln!("guard: {name} failed ({code})");
            return code;
        }
    }
    0
}
