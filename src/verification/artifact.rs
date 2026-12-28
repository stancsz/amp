use super::Check;
use serde::Deserialize;
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{fmt::Write, fs::File, io::Read, path::PathBuf};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    expected_path: PathBuf,
    observed_path: PathBuf,
    expected_sha256: Option<String>,
}

pub(super) fn digest(mut file: File) -> std::io::Result<String> {
    let mut hash = Sha256::new();
    let mut buffer = [0; 16384];
    loop {
        let size = file.read(&mut buffer)?;
        if size == 0 {
            break;
        }
        hash.update(&buffer[..size]);
    }
    let mut hex = String::with_capacity(64);
    for byte in hash.finalize() {
        write!(hex, "{byte:02x}").unwrap();
    }
    Ok(hex)
}

pub(super) fn check(data: &[u8]) -> Check {
    let r: Request = serde_json::from_slice(data).map_err(|_| "invalid_request")?;
    if [&r.expected_path, &r.observed_path]
        .iter()
        .any(|p| p.as_os_str().is_empty())
        || r.expected_sha256
            .as_ref()
            .is_some_and(|d| d.len() != 64 || !d.bytes().all(|b| b.is_ascii_hexdigit()))
    {
        return Err("invalid_expectation");
    }
    let fail =
        |reason| Ok(json!({"status":"failed","reason":reason,"observed_path":r.observed_path}));
    let (Ok(expected), Ok(observed)) = (
        r.expected_path.canonicalize(),
        r.observed_path.canonicalize(),
    ) else {
        return fail("path_unavailable");
    };
    if expected != observed {
        return fail("path_mismatch");
    }
    if !observed.is_file() {
        return fail("not_file");
    }
    let Ok(hash) = File::open(&observed).and_then(digest) else {
        return fail("read_failed");
    };
    let matched = r
        .expected_sha256
        .as_ref()
        .is_none_or(|d| d.eq_ignore_ascii_case(&hash));
    let reason = match (matched, r.expected_sha256.is_some()) {
        (false, _) => "digest_mismatch",
        (true, true) => "path_and_digest_match",
        (true, false) => "path_match",
    };
    Ok(json!({
        "status": if matched { "verified" } else { "failed" },
        "reason": reason,
        "observed_path": observed,
        "sha256": hash,
    }))
}

#[cfg(test)]
mod checks {
    use super::*;

    #[test]
    fn path_and_version_are_independent() {
        let verify = |path: &str, digest: &str| {
            let packet = json!({
                "expected_path": "Cargo.toml",
                "observed_path": path,
                "expected_sha256": digest,
            });
            check(packet.to_string().as_bytes()).unwrap()
        };
        let hash = format!("{:x}", Sha256::digest(include_bytes!("../../Cargo.toml")));
        assert_eq!(verify("./Cargo.toml", &hash)["status"], "verified");
        assert_eq!(verify("Cargo.lock", &hash)["reason"], "path_mismatch");
        assert_eq!(
            verify("Cargo.toml", &"0".repeat(64))["reason"],
            "digest_mismatch"
        );
    }
}
