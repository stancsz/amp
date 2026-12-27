use super::{Check, artifact::digest};
use serde::Deserialize;
use serde_json::json;
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::File,
    path::PathBuf,
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    expected: Vec<String>,
    evidence: BTreeMap<String, Evidence>,
    #[serde(default)]
    inspected_now: BTreeSet<String>,
    #[serde(default)]
    candidates: BTreeMap<String, Candidate>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Candidate {
    benefit: u32,
    effort: u32,
    basis: String,
    check: String,
    #[serde(default)]
    blocked: bool,
}

// Compare ratios by cross multiplication. Preserve request order on ties.
fn prioritize(r: &Request, open: &BTreeMap<&String, &str>) -> serde_json::Value {
    let mut ready = Vec::new();
    let mut missing = Vec::new();
    let mut value = 0u64;
    let mut work = 0u64;
    for id in r.expected.iter().filter(|id| open.contains_key(*id)) {
        let Some(c) = r
            .candidates
            .get(id)
            .filter(|c| c.effort > 0 && !c.basis.trim().is_empty() && !c.check.trim().is_empty())
        else {
            missing.push(id);
            continue;
        };
        value += u64::from(c.benefit);
        work += u64::from(c.effort);
        if !c.blocked {
            ready.push((id, c));
        }
    }
    ready.sort_by(|(_, a), (_, b)| {
        (u64::from(b.benefit) * u64::from(a.effort))
            .cmp(&(u64::from(a.benefit) * u64::from(b.effort)))
    });
    let Some((id, c)) = ready.first() else {
        return json!({"next":null,"missing_inputs":missing});
    };
    // The skill budgets at most twenty minutes including verification.
    if c.effort > 20 {
        return json!({"next":null,"split":id,"parent_check":c.check,"missing_inputs":missing});
    }
    let mut result = json!({"next":id,"check":c.check,"basis":c.basis,"missing_inputs":missing});
    if missing.is_empty() && value > 0 {
        result["estimated_effort"] = json!([c.effort, work]);
        result["estimated_value"] = json!([c.benefit, value]);
        result["target_met"] =
            json!(u64::from(c.effort) * 5 <= work && u64::from(c.benefit) * 5 >= value * 4);
    }
    result
}

#[derive(Deserialize, Default)]
#[serde(default, deny_unknown_fields)]
struct Evidence {
    inspected: String,
    observed: String,
    why: String,
    files: BTreeMap<PathBuf, String>,
    recheck: Option<String>,
}

impl Evidence {
    fn gap(&self, inspected_now: bool) -> Option<&'static str> {
        if [&self.inspected, &self.observed, &self.why]
            .iter()
            .any(|s| s.trim().is_empty())
        {
            return Some("incomplete_observation");
        }
        for (path, expected) in &self.files {
            if !path.is_absolute() || !path.is_file() {
                return Some("file_unavailable");
            }
            let Ok(actual) = File::open(path).and_then(digest) else {
                return Some("read_failed");
            };
            if !actual.eq_ignore_ascii_case(expected) {
                return Some("digest_mismatch");
            }
        }
        if self.files.is_empty() || self.recheck.is_some() {
            if self.recheck.as_deref().is_none_or(|s| s.trim().is_empty()) {
                return Some("missing_recheck_rule");
            }
            if !inspected_now {
                return Some("inspection_required");
            }
        }
        None
    }
}

pub(super) fn check(data: &[u8]) -> Check {
    let r: Request = serde_json::from_slice(data).map_err(|_| "invalid_request")?;
    let mut seen = BTreeSet::new();
    let mut reopen = BTreeMap::new();
    if r.expected.is_empty() {
        return Err("missing_outcomes");
    }
    for id in &r.expected {
        if id.trim().is_empty() || !seen.insert(id) {
            return Err("invalid_outcome");
        }
        let gap = match r.evidence.get(id) {
            None => Some("missing_evidence"),
            Some(e) => e.gap(r.inspected_now.contains(id)),
        };
        if let Some(reason) = gap {
            reopen.insert(id, reason);
        }
    }
    let priority = prioritize(&r, &reopen);
    Ok(
        json!({"status": if reopen.is_empty() {"verified"} else {"failed"}, "reopen": reopen,"priority":priority}),
    )
}
