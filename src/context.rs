//! Local preflight for Codex and native API advisor questions.
use crate::{config::Profile, contract::Request};

pub fn applies(provider: Option<&str>, profile: &Profile) -> bool {
    if provider == Some("openai-api") && profile.route.is_some() {
        return true;
    }
    matches!(provider, Some("codex" | "openai-api"))
        && matches!(
            profile.model.as_str(),
            "gpt-6.2-sol" | "gpt-6.2-astra" | "gpt-6.3-astra"
        )
}

fn words(text: &str) -> Vec<String> {
    text.split(|c: char| !c.is_alphanumeric())
        .filter(|word| !word.is_empty())
        .map(str::to_lowercase)
        .collect()
}

fn meaningful(text: &str) -> bool {
    let tokens = words(text);
    !tokens.is_empty()
        && !matches!(
            tokens.join(" ").as_str(),
            "todo" | "tbd" | "placeholder" | "unknown" | "none" | "n a" | "no evidence yet"
        )
}

pub fn check(request: &Request) -> Result<(), &'static str> {
    let Request::Ask {
        goal,
        evidence,
        constraints,
        ..
    } = request
    else {
        return Ok(());
    };
    let mut objective = None;
    let mut approach = None;
    let mut question = None;
    for line in goal.lines().filter(|line| !line.trim().is_empty()) {
        let (label, value) = line.split_once(':').ok_or("insufficient_context")?;
        let slot = match label.trim().to_ascii_lowercase().as_str() {
            "objective" => &mut objective,
            "proposed approach" => &mut approach,
            "unresolved question" => &mut question,
            _ => return Err("insufficient_context"),
        };
        if slot.replace(value.trim()).is_some() || !meaningful(value) {
            return Err("insufficient_context");
        }
    }
    let (Some(objective), Some(approach), Some(question)) = (objective, approach, question) else {
        return Err("insufficient_context");
    };
    let fields = [objective, approach, question].map(words);
    if fields[0] == fields[1] || fields[0] == fields[2] || fields[1] == fields[2] {
        return Err("insufficient_context");
    }
    let mut seen: std::collections::HashSet<_> = fields.into_iter().collect();
    seen.insert(words(goal));
    if evidence.is_empty() || constraints.is_empty() {
        return Err("insufficient_context");
    }
    for text in evidence.iter().chain(constraints) {
        if !meaningful(text) || !seen.insert(words(text)) {
            return Err("insufficient_context");
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{Value, json};

    fn packet() -> Value {
        json!({
            "schema_version": 1,
            "operation": "ask",
            "goal": "Objective: Preserve providers\nProposed approach: Compare builds\nUnresolved question: Which control catches loss?",
            "evidence": ["Current build enables Codex"],
            "constraints": ["Do not contact providers"],
            "payload": {}
        })
    }

    fn validate(value: Value) -> Result<(), &'static str> {
        let request = crate::parse(&serde_json::to_vec(&value).unwrap())
            .unwrap()
            .validate()
            .unwrap();
        check(request.request())
    }

    #[test]
    fn requires_distinct_grounded_fields() {
        assert_eq!(validate(packet()), Ok(()));
        for (key, value) in [
            ("evidence", json!([])),
            ("constraints", json!(["N/A"])),
            ("evidence", json!(["Which control catches loss?"])),
            (
                "evidence",
                json!([
                    "Current build enables Codex",
                    "current build enables codex!"
                ]),
            ),
            ("constraints", json!(["Current build enables Codex"])),
            (
                "goal",
                json!("Objective: Same\nProposed approach: Same\nUnresolved question: Why?"),
            ),
        ] {
            let mut value_packet = packet();
            value_packet[key] = value;
            assert_eq!(validate(value_packet), Err("insufficient_context"));
        }
        let mut unicode = packet();
        unicode["evidence"] = json!(["La versión incluye Codex"]);
        unicode["constraints"] = json!(["保留所有历史记录"]);
        assert_eq!(validate(unicode), Ok(()));
    }
}
