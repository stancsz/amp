use crate::contract::{Request, Response};
use rusqlite::{Connection, OpenFlags, params};
use std::{
    env, fs, io,
    path::PathBuf,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

pub struct Archive {
    path: PathBuf,
    packet: Option<String>,
}

impl Archive {
    // The private directory is the opt-in. Never create it during dispatch.
    pub fn local() -> Option<Self> {
        if env::var_os("AMP_HISTORY").as_deref() == Some("0".as_ref()) {
            return None;
        }
        let dir = env::home_dir()?.join(".amp/history");
        if !dir.is_absolute() {
            return None;
        }
        match fs::symlink_metadata(&dir) {
            Err(e) if e.kind() == io::ErrorKind::NotFound => return None,
            Ok(meta) if meta.is_dir() => {
                #[cfg(unix)]
                {
                    use std::os::unix::fs::PermissionsExt;
                    if meta.permissions().mode() & 0o077 != 0 {
                        eprintln!("history_directory_not_private");
                        return None;
                    }
                }
            }
            _ => {
                eprintln!("history_directory_unavailable");
                return None;
            }
        }
        Some(Self {
            path: dir.join("consultations.sqlite3"),
            packet: None,
        })
    }

    pub fn capture(&mut self, request: &Request) {
        self.packet = serde_json::to_string(request).ok().map(mask);
    }

    pub fn save(self, response: &Response<'_>) -> Result<(), Box<dyn std::error::Error>> {
        let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis() as i64;
        let packet = if response.receipt.dispatch_count == 1 {
            Some(self.packet.ok_or("missing request")?)
        } else {
            None
        };
        let db = Connection::open_with_flags(
            self.path,
            OpenFlags::SQLITE_OPEN_READ_WRITE
                | OpenFlags::SQLITE_OPEN_CREATE
                | OpenFlags::SQLITE_OPEN_NOFOLLOW,
        )?;
        db.busy_timeout(Duration::from_secs(5))?;
        db.execute_batch(include_str!("history.sql"))?;
        db.execute(
            "INSERT INTO consultations
             (receipt_id, recorded_at_ms, receipt, request, response,
              input_source, output_source, receipt_source)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, 'rust', 'rust')",
            params![
                response.receipt_id,
                now,
                mask(serde_json::to_string(&response.receipt)?),
                packet,
                mask(serde_json::to_string(response)?),
                packet.as_ref().map(|_| "rust")
            ],
        )?;
        Ok(())
    }
}

// Mask common tokens in the archive copy only. Token characters never include
// JSON delimiters. This is best effort, not a guarantee of secret removal.
fn mask(text: String) -> String {
    let bytes = text.as_bytes();
    let mut out = String::new();
    let mut start = 0;
    let mut i = 0;
    while i < bytes.len() {
        let tail = &bytes[i..];
        let (prefix, min) = if tail.len() >= 7 && tail[..7].eq_ignore_ascii_case(b"bearer ") {
            (7, 12)
        } else if tail.len() >= 3 && tail[..3].eq_ignore_ascii_case(b"sk-") {
            (3, 20)
        } else if tail.len() >= 4
            && tail[..2].eq_ignore_ascii_case(b"gh")
            && b"pousr".contains(&tail[2].to_ascii_lowercase())
            && tail[3] == b'_'
        {
            (4, 20)
        } else {
            i += 1;
            continue;
        };
        let len = tail[prefix..]
            .iter()
            .take_while(|b| {
                b.is_ascii_alphanumeric() || b"_-".contains(b) || (prefix == 7 && b".~".contains(b))
            })
            .count();
        if len >= min {
            out.push_str(&text[start..i]);
            out.push_str("[redacted]");
            i += prefix + len;
            start = i;
        } else {
            i += 1;
        }
    }
    if start == 0 {
        return text;
    }
    out.push_str(&text[start..]);
    out
}
