#[test]
fn identifies_amp() {
    let version = std::process::Command::new(env!("CARGO_BIN_EXE_amp"))
        .arg("--version")
        .output()
        .unwrap();
    assert!(version.status.success());
    assert_eq!(
        String::from_utf8(version.stdout).unwrap().trim(),
        concat!("amp ", env!("CARGO_PKG_VERSION"))
    );
    let output = std::process::Command::new(env!("CARGO_BIN_EXE_amp"))
        .output()
        .unwrap();
    assert!(output.status.success());
    assert!(
        String::from_utf8(output.stdout)
            .unwrap()
            .contains("Inference is unavailable")
    );
}

#[test]
fn help_is_local_and_examples_validate() {
    use std::io::Write;
    use std::process::{Command, Stdio};

    let binary = env!("CARGO_BIN_EXE_amp");
    let help = |args: &[&str]| {
        let output = Command::new(binary)
            .args(args)
            .env("BABY_ASTRA_PROFILE", "invalid-profile-for-help")
            .env("CODEX_HOME", "nonexistent")
            .output()
            .unwrap();
        assert!(output.status.success(), "{args:?}");
        assert!(output.stderr.is_empty());
        String::from_utf8(output.stdout).unwrap()
    };

    let root = help(&["--help"]);
    assert_eq!(root, help(&["-h"]));
    assert_eq!(root, help(&["help"]));
    for command in [
        "validate", "run", "decide", "config", "guard", "task", "verify", "swarm",
    ] {
        assert!(help(&[command, "--help"]).contains(&format!("Usage: amp {command}")));
        assert_eq!(help(&[command, "-h"]), help(&["help", command]));
    }
    for (cmd, verbs) in [
        ("config", "resolve"),
        ("task", "append show"),
        ("verify", "tests artifact outcomes"),
        ("swarm", "status attention init message"),
    ] {
        for verb in verbs.split_whitespace() {
            let group = help(&[cmd, "--help"]);
            assert!(group.contains(verb));
            assert_eq!(help(&[cmd, verb, "--help"]), group);
            assert_eq!(help(&[cmd, verb, "-h"]), group);
            assert_eq!(help(&["help", cmd, verb]), group);
        }
    }
    assert!(help(&["watch", "--help"]).contains("$amp watch in chat"));
    assert_eq!(help(&["help", "watch"]), help(&["watch", "-h"]));
    assert!(root.contains(
        "--provider fake|codex|openai-api|gemini-api|ollama|openrouter|openai-compatible|advisor"
    ));
    assert!(root.contains("receipt.dispatch_count"));
    assert!(root.contains(if cfg!(feature = "codex") {
        "Codex provider: enabled"
    } else {
        "Codex provider: disabled"
    }));

    let examples: Vec<_> = root
        .lines()
        .map(str::trim)
        .filter(|line| line.starts_with('{'))
        .collect();
    assert_eq!(examples.len(), 4);
    for example in examples {
        let mut child = Command::new(binary)
            .args(["validate", "--request", "-", "--profile", "default-v1"])
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        child
            .stdin
            .take()
            .unwrap()
            .write_all(example.as_bytes())
            .unwrap();
        let output = child.wait_with_output().unwrap();
        assert!(output.status.success(), "{example}");
        let result: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
        assert_eq!(result["valid"], true);
    }
}

#[test]
fn help_does_not_intercept_other_arguments() {
    use std::process::Command;
    let binary = env!("CARGO_BIN_EXE_amp");
    for args in [
        ["task", "bogus", "--help"],
        ["verify", "test", "-h"],
        ["help", "swarm", "bogus"],
        ["watch", "start", "--help"],
        ["config", "bad", "--help"],
    ] {
        assert!(
            !Command::new(binary)
                .args(args)
                .output()
                .unwrap()
                .status
                .success()
        );
    }
    let output = Command::new(binary)
        .args(["--help", "--json"])
        .output()
        .unwrap();
    assert_eq!(output.status.code(), Some(4));
    let result: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(result["code"], "invalid_cli");
    assert_eq!(result["receipt"]["dispatch_count"], 0);

    let output = Command::new(binary)
        .args(["decide", "--help", "--options", "A,B", "--provider", "fake"])
        .output()
        .unwrap();
    assert!(output.status.success());
    assert_eq!(String::from_utf8(output.stdout).unwrap().trim(), "A");
}
