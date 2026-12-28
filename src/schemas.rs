use crate::{config::Profile, contract::*};
use schemars::schema_for;
use serde_json::{Value, json};

// Constraints involving several fields cannot be inferred from serde attributes.
fn profile(v: &mut Value) {
    let props = &mut v["properties"];
    props["name"]["pattern"] = json!("^[a-z0-9-]{1,48}$");
    props["model"]["anyOf"] = json!([{"enum":["gpt-6.2-sol","gpt-6.3-astra", "gpt-6.2-astra", "gpt-6-luna", "fake"]},{"pattern":"^[a-zA-Z0-9._:/-]{1,192}$"}]);
    props["revision"]["minimum"] = json!(1);
    for (field, max) in [
        ("answer", 8192),
        ("context", 65536),
        ("edit_words", 2048),
        ("prompt_tokens", 8192),
        ("timeout_ms", 120000),
    ] {
        props[field]["minimum"] = json!(1);
        props[field]["maximum"] = json!(max);
    }
}

fn receipt(v: &mut Value) {
    v["properties"]["outcome"]["enum"] = json!([
        "completed",
        "insufficient",
        "abstained",
        "rejected",
        "failed",
        "incomplete",
        "uncertain"
    ]);
    v["properties"]["modality"]["const"] = json!("text");
    v["properties"]["receipt_id"]["pattern"] = json!("^[0-9a-f]{32}$");
    v["required"] = json!(
        v["properties"]
            .as_object()
            .unwrap()
            .keys()
            .filter(|k| *k != "attachments" && *k != "request_metrics")
            .collect::<Vec<_>>()
    );
    v["if"] = json!({"properties":{"outcome":{"const":"rejected"}}});
    v["then"] = json!({"properties":{"dispatch_count":{"const":0}}});
    v["else"] = json!({"properties":{"dispatch_count":{"const":1},"operation":{"type":"string"},"profile":{"type":"object"}}});
}

fn response(v: &mut Value) {
    receipt(&mut v["$defs"]["Receipt"]);
    for branch in v["oneOf"].as_array_mut().unwrap() {
        let status = branch["properties"]["status"]["const"].clone();
        branch["properties"]["receipt"] = json!({"properties":{"outcome":{"const":status}}});
        if status == "completed" {
            branch["not"] = json!({"required":["code"]});
            branch["oneOf"] = json!([]);
            for (op, kinds) in [
                ("decide", vec!["selection"]),
                ("improve", vec!["pass", "correction"]),
                ("ask", vec!["insight"]),
                ("prompt", vec!["brief"]),
            ] {
                branch["oneOf"].as_array_mut().unwrap().push(json!({"required":["operation"],"properties":{"operation":{"const":op},"contribution":{"properties":{"type":{"enum":kinds}}}}}));
            }
        } else {
            branch["not"] = json!({"required":["contribution"]})
        }
    }
}

#[test]
fn published_schemas() {
    for (name, schema) in [
        ("request", schema_for!(Request)),
        ("response", schema_for!(Response)),
        ("receipt", schema_for!(Receipt)),
        ("profile", schema_for!(Profile)),
    ] {
        let mut v = json!(schema);
        match name {
            "profile" => profile(&mut v),
            "request" => {
                for item in v["oneOf"].as_array_mut().unwrap() {
                    item["properties"]["goal"]["pattern"] = json!(r"\S")
                }
                let defs = &mut v["$defs"];
                defs["OptionItem"]["properties"]["id"]["pattern"] = json!("^[A-Za-z0-9_-]{1,64}$");
                defs["OptionItem"]["properties"]["id"]["not"] =
                    json!({"enum":["OTHER","INSUFFICIENT","PASS","ABSTAIN"]});
                for (kind, field) in [("OptionItem", "text"), ("Edit", "draft"), ("Brief", "task")]
                {
                    defs[kind]["properties"][field]["pattern"] = json!(r"\S")
                }
            }
            _ => {
                profile(&mut v["$defs"]["Profile"]);
                if name == "response" {
                    response(&mut v)
                } else {
                    receipt(&mut v)
                }
            }
        }
        let path = format!("schemas/{name}-v1.json");
        let text = serde_json::to_string_pretty(&v).unwrap() + "\n";
        if std::env::var("BABYASTRA_GENERATE_SCHEMAS").as_deref() == Ok("1") {
            std::fs::write(&path, &text).unwrap()
        }
        assert_eq!(std::fs::read_to_string(path).unwrap(), text);
    }
}

#[test]
fn malformed_input_never_panics_or_becomes_a_valid_request() {
    let mut seed = 7919u32;
    for len in 0..1024 {
        let bytes: Vec<_> = (0..len)
            .map(|_| {
                seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
                (seed >> 24) as u8
            })
            .collect();
        assert!(crate::parse(&bytes).and_then(Request::validate).is_err());
    }
    let valid = include_bytes!("../tests/fixtures/decide.json");
    for n in 0..valid.len() - 1 {
        assert!(crate::parse(&valid[..n]).is_err())
    }
}
