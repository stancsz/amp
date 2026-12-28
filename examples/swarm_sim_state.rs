#[allow(dead_code)]
#[path = "../src/swarm/domain.rs"]
mod domain;
#[allow(dead_code)]
#[path = "../src/swarm/views.rs"]
mod views;

use serde_json::{Value, json};
use std::io::{self, BufRead, Write};

fn main() {
    let mut state = domain::State::default();
    let stdout = io::stdout();
    let mut out = stdout.lock();
    for line in io::stdin().lock().lines().map_while(Result::ok) {
        let response = match serde_json::from_str::<Value>(&line) {
            Ok(input) => {
                let now = input["time"].as_u64().unwrap_or(0);
                let mut event = input["event"].clone();
                // The simulated host supplies a synthetic readback. This is
                // not evidence of a real host send or acknowledgment.
                if (event["op"] == "ack"
                    || (event["op"] == "delivery" && event["status"] == "sent"))
                    && let Some(id) = event["id"].as_str()
                    && let Some(message) = state.messages.get(id)
                    && let Some(recipient) = state.agents.get(&message.to)
                {
                    event["observation"] = json!({"message_id":id,"recipient":message.to,
                            "body":message.body,"host":recipient.host,"thread":recipient.thread,
                            "turn":format!("sim-{id}")});
                    if event["op"] == "ack" {
                        event["acknowledgment"] = json!("simulated recipient acknowledgment");
                    }
                }
                // Journal::append fences expired actors before applying domain events.
                let actor = event["actor"].as_str().unwrap_or("");
                let expired = actor != state.orchestrator
                    && state
                        .agents
                        .get(actor)
                        .is_some_and(|a| now >= a.last_seen.saturating_add(1800));
                if let Some(view) = input["view"].as_str() {
                    match views::read(view, &state, &input["args"], now) {
                        Ok(value) => json!({"ok":true,"view":value}),
                        Err(error) => json!({"ok":false,"error":error}),
                    }
                } else {
                    let applied = if expired {
                        Err("expired agent lease".to_string())
                    } else {
                        state.apply_new(event, now)
                    };
                    match applied {
                        Ok(()) => json!({"ok":true,"state":state}),
                        Err(error) => json!({"ok":false,"error":error}),
                    }
                }
            }
            Err(error) => json!({"ok":false,"error":error.to_string()}),
        };
        if writeln!(out, "{response}")
            .and_then(|_| out.flush())
            .is_err()
        {
            break;
        }
    }
}
