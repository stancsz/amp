//! Human-readable, local-only help for the v1 CLI.

const OVERVIEW: &str = r#"amp - one bounded contribution per request

Usage:
  amp swarm <verb> PROJECT_DIR [JSON_OBJECT|-]
  amp task show JOURNAL | amp task append JOURNAL --request <FILE|->
  amp verify <artifact|tests|outcomes> --request <FILE|->
  amp guard --request <FILE|-> [--timeout SECONDS]
  amp validate --request <FILE|-> [--attach FILE] [PROFILE OPTIONS]
  amp run --request <FILE|-> --provider <fake|codex|openai-api|gemini-api|ollama|openrouter|openai-compatible|advisor> [OPTIONS]
  amp decide "GOAL" --options A,B --provider <fake|codex|openai-api|gemini-api|ollama|openrouter|openai-compatible|advisor> [OPTIONS]
  amp config resolve [--operation <decide|improve|ask|prompt>] [PROFILE OPTIONS]
  amp --help | -h | --version

Swarm tracks team tasks, evidence and handoffs. The host launches workers.
Watch is optional scheduled thread monitoring in chat. See amp watch --help.
For command-specific help, use e.g. amp task append --help.

Agent workflow:
  1. Choose one operation and prepare a focused JSON request.
  2. Validate it locally; validation does not dispatch or write receipts.
  3. Run once with an explicitly selected provider, then check the result.
  4. Independently verify the contribution against your acceptance check.
     Stop on insufficient evidence, abstention, partial output, or uncertainty.
     Do not automatically retry or chain consultations.
"#;

const REQUEST: &str = r#"Request format (v1):
  --request FILE reads one UTF-8 JSON document; --request - reads stdin.
  Required: schema_version (1), operation, goal, payload. Optional: evidence
  and constraints, both arrays of nonblank strings. Unknown keys are rejected.

  decide  Choose between at least two distinct labeled options.
  {"schema_version":1,"operation":"decide","goal":"Choose a migration","payload":{"options":[{"id":"A","text":"Extend v1"},{"id":"B","text":"Separate v2"}],"why":true}}

  improve Correct one draft, or return a pass.
  {"schema_version":1,"operation":"improve","goal":"Correct the arithmetic","payload":{"draft":"2 + 2 = 5"}}

  ask     Resolve one question. Put the question in goal, evidence at the
          top level, and leave payload empty. Sol and Astra need all three
          labeled lines, distinct observations and binding constraints.
  {"schema_version":1,"operation":"ask","goal":"Objective: Restore exports.\nProposed approach: Revert the parser.\nUnresolved question: Which test isolates the cause?","evidence":["CSV fails while JSON works."],"constraints":["Keep the schema unchanged."],"payload":{}}

  prompt  Prepare a complete brief for one task.
  {"schema_version":1,"operation":"prompt","goal":"Write a test brief","payload":{"task":"Fail when zero tests execute."}}

Examples (save any request above as request.json):
  amp validate --request request.json
  amp run --request request.json --provider fake
  PowerShell stdin: Get-Content request.json -Raw | amp validate --request -

Reviewed skill workflow (substitute the selected model and private paths):
  amp validate --request - --review --tier routine --model MODEL
  amp run --provider advisor --tier routine --request - --model MODEL --review-sha256 HASH --once FILE
  Check model and use the local review_sha256 from validation. Keep the request,
  profile and ordered attachments identical. Changes require fresh review.
  FILE is one exclusive intent marker per task. Reuse its path on resume.
  An existing marker blocks dispatch even when empty. Never retry a lost result.
  With an existing task journal add --journal JOURNAL and, for a reserved
  judgment only, --final-review. See amp task --help. No flags grant permission.

Attachments: repeat --attach FILE for local PNG, JPEG, WAV or UTF-8 text/source.
  Maximum four files; WAV excerpts total at most 15 seconds. Use a locally
  prepared contact sheet for video. Review and authorize all supplied data.
"#;

const RUN: &str = r#"Run and decide options:
  --provider fake|codex|openai-api|gemini-api|ollama|openrouter|openai-compatible|advisor  Required for dispatch. Fake is synthetic.
  --receipt-file FILE   Write v1 receipts here instead of ~/.amp/telemetry.jsonl.
  --no-telemetry        Disable local logging for this run or decide.
                        AMP_TELEMETRY=0 disables automatic logging.
  Local history         A private ~/.amp/history directory enables request and
                        response storage in consultations.sqlite3, including
                        custom receipt files. AMP_HISTORY=0 skips history.
  --fixture NAME        Fake only: ok, pass, insufficient, abstained,
                        interrupted, timeout, failed, malformed, invented.
  --attach FILE         Repeat for reviewed local attachments.
  --json                Structured output (run always emits JSON).

Decide shorthand:
  amp decide "Choose a label" --options A,B --why --provider fake --json
  --options A,B         Comma-separated option IDs, also used as descriptions.
  --why                 Request one reason for the selection.
  Use run with a JSON packet when IDs and descriptions differ.
  Plain decide output is the chosen ID and an optional second-line reason.
"#;

const PROFILE: &str = r#"Profile options:
  --profile NAME|FILE   default-v1, compact-v1, full-evidence-v1, or a .toml file
  --model MODEL         gpt-6.2-sol (default), gpt-6.3-astra, gpt-6.2-astra, gpt-6-luna, fake, gemini-4-carbon, gemini-3.5-flash-lite, or a supported local model
  --effort LEVEL        low, medium, high
  --context N           Context target (default 800)
  --answer N            Answer token target (default 100)
  --edit-words N        Correction word target (default 25)
  --prompt-tokens N     Brief token target (default 250)
  --timeout-ms N        Deadline (default 30000, range 1-120000)
  Token and word targets are soft; --hard-tokens is unsupported.
  Inspect resolved values with amp config resolve --operation ask.
  Precedence: flags, operation-specific BABY_ASTRA_* variables, global
  BABY_ASTRA_* variables, AMP_* environment, ~/.env, selected profile.
  --provider advisor uses API with OPENAI_API_KEY, Codex if absent unless pinned.
  Authorize billing with AMP_AUTHORIZED_PROVIDER. Use --tier routine or
  --tier strong (Astra medium). Configure AMP_ROUTINE_* or AMP_STRONG_*:
  PROVIDER, MODEL, EFFORT, BASE_URL and API_KEY. External tiers are text only.
"#;

const RESULTS: &str = r#"Results and exit codes:
  0  Completed or successful inspection; 2 insufficient evidence; 3 abstained;
  4  Rejected before dispatch; 5 provider failure; 6 incomplete/invalid output;
  7  Uncertain dispatch outcome; 8 receipt write failure; 9 stdout write failure.
  In JSON, inspect status, contribution, receipt.dispatch_count, and usage.
  Only completed results can carry contributions. Fake output is never advice.
  A completed decision must match a submitted option. Verify other advice locally.
"#;

fn is_help(arg: &str) -> bool {
    matches!(arg, "--help" | "-h")
}

fn topic(arg: &str) -> Option<&str> {
    match arg {
        "validate" | "run" | "decide" | "config" | "guard" | "verify" | "task" | "swarm"
        | "watch" => Some(arg),
        _ => None,
    }
}

pub fn requested(args: &[String]) -> Option<&str> {
    let path = match args {
        [cmd, rest @ ..] if cmd == "help" => rest,
        [rest @ .., flag] if is_help(flag) => rest,
        _ => return None,
    };
    match path {
        [] => Some(""),
        [cmd] => topic(cmd),
        [cmd, sub] => match (cmd.as_str(), sub.as_str()) {
            ("task", "append" | "show")
            | ("verify", "artifact" | "tests" | "outcomes")
            | ("config", "resolve") => Some(cmd),
            ("swarm", verb)
                if crate::swarm::READS.contains(&verb) || crate::swarm::WRITES.contains(&verb) =>
            {
                Some(cmd)
            }
            _ => None,
        },
        _ => None,
    }
}

pub fn render(topic: &str) -> String {
    if topic == "watch" {
        return "Watch is optional scheduled monitoring of approved threads. Ask for $amp watch in chat.\nSwarm does not start Watch. This help starts no schedule.\n".into();
    }
    if topic == "swarm" {
        return format!(
            "Usage: amp swarm <verb> PROJECT_DIR [JSON_OBJECT|-]\nSwarm tracks team tasks, evidence and handoffs. The host launches workers.\nReads: {}.\nWrites: {}. Writes require request_id and accept if_sequence.\nJournal: PROJECT_DIR/.amp/swarm. SQLite index: PROJECT_DIR/.amp/swarm-registry.sqlite3. Use - for stdin. No host calls are made.\n",
            crate::swarm::READS.join(", "),
            crate::swarm::WRITES.join(", ")
        );
    }
    if topic == "task" {
        return r#"Usage: amp task append JOURNAL --request <FILE|->
       amp task show JOURNAL
Offline handoff example. Append each synthetic line separately to a fresh
private journal using amp task append JOURNAL --request - and inspect with show.
{"seq":1,"event":{"kind":"start","objective":"Verify export","outcomes":[{"id":"export","checks":["file.opens=yes"]}]}}
{"seq":2,"event":{"kind":"reserve"}}
{"seq":3,"event":{"kind":"recommend","id":"check","outcome":"export","action":"Reopen export","proof":"file.opens=yes"}}
{"seq":4,"event":{"kind":"observe","fact":"file.opens=yes","version":1,"source":"reader"}}
{"seq":5,"event":{"kind":"change","target":"file"}}
Resume here. Expect reserved, pending advice and file.opens=yes at version 2.
After performing the action and checking the replacement:
{"seq":6,"event":{"kind":"act","id":"check"}}
{"seq":7,"event":{"kind":"observe","fact":"file.opens=yes","version":2,"source":"reader"}}
Now next.final_review is true. Stop the example here. Real, authorized runs
with --once FILE --journal JOURNAL append consult_intent and consult_result.
Allow 20 ordinary consultations with distinct markers. Add --final-review only for a separately requested reservation. Treat unknown or spent as unavailable.
Only after independently verifying a completed non-synthetic review append
a reviewed event with its receipt ID. Log usage separately if needed.
Events: start, method, observe, change, recommend, act, reject, block, job, finish,
supersede, pause, resume, usage, reserve, consult_intent, consult_result, reviewed.
Exit 0 means replay succeeded. Inspect decision, next and outcomes for delivery.
"#.into();
    }
    if topic == "verify" {
        return "Usage: amp verify <artifact|tests|outcomes> --request <FILE|->\nOutcomes JSON: expected labels, evidence map, optional candidates and inspected_now. See docs/reference/EXECUTION.md.\nArtifact JSON: expected_path, observed_path, optional expected_sha256.\nTests JSON: runner (cargo or unittest), exit_code, output (complete text), optional expected_tests (exact verbose names).\nFor a named Cargo gate use single_suite=true and run one package and target.\nExit: 0 verified, 1 failed, 2 invalid request.\n".into();
    }
    if topic == "guard" {
        return "Usage: amp guard --request <FILE|-> [--timeout SECONDS]\nTrusted JSON only: preflight and broad argv arrays. Runs local commands in order.\nDefault 60 seconds per child. Exits 2 for invalid input, 124 on timeout, 126 on launch failure, otherwise child status.\n".into();
    }
    let mut sections = vec![match topic {
        "validate" => "Usage: amp validate --request <FILE|-> [--attach FILE] [PROFILE OPTIONS]\n",
        "run" => {
            "Usage: amp run --request <FILE|-> --provider <fake|codex|openai-api|gemini-api|ollama|openrouter|openai-compatible|advisor> [OPTIONS]\n"
        }
        "decide" => {
            "Usage: amp decide \"GOAL\" --options A,B --provider <fake|codex|openai-api|gemini-api|ollama|openrouter|openai-compatible|advisor> [OPTIONS]\n"
        }
        "config" => {
            "Usage: amp config resolve [--operation <decide|improve|ask|prompt>] [PROFILE OPTIONS]\n"
        }
        _ => OVERVIEW,
    }];
    if matches!(topic, "" | "validate" | "run") {
        sections.push(REQUEST);
    }
    if matches!(topic, "" | "run" | "decide") {
        sections.push(RUN);
        sections.push(if cfg!(feature = "ollama") {
            "Ollama provider: enabled in this build. Explicitly select --provider ollama and\n  --model qwen3.5:4b, gemma4:e4b, or nemotron-3.5-bolt:e4b. Sends one request to local 127.0.0.1:11434;\n  no credentials, custom endpoint, tools or audio are supported.\n"
        } else {
            "Ollama provider: disabled in this build. Build with --features ollama to enable;\n  supports only local qwen3.5:4b, gemma4:e4b, or nemotron-3.5-bolt:e4b at 127.0.0.1:11434.\n"
        });
        sections.push(if cfg!(feature = "codex") {
            "Codex provider: enabled in this build. Requires file-backed ChatGPT sign-in\n  and explicit authorization for the request and attachments.\n"
        } else {
            "Codex provider: disabled in this build. Build with --features codex to enable;\n  requires file-backed ChatGPT sign-in and authorization for all supplied data.\n"
        });
        sections.push(if cfg!(feature = "openrouter") {
            "OpenRouter provider: enabled. Supports OpenRouter and OpenAI-compatible Chat Completions via --provider advisor. Separate API key and billing.\n"
        } else {
            "OpenRouter provider: disabled. Build with --features openrouter.\n"
        });
        sections.push(if cfg!(feature = "gemini-api") {
            "Gemini API provider: enabled. Select --provider gemini-api and --model gemini-4-carbon or gemini-3.5-flash-lite. Reads GEMINI_API_KEY from the process or ~/.env. Fixed Google endpoint; billing and quota apply.\n"
        } else {
            "Gemini API provider: disabled. Build with --features gemini-api to enable.\n"
        });
        sections.push(if cfg!(feature = "openai-api") {
            "OpenAI API provider: enabled in this build. Explicitly select --provider openai-api and --model gpt-6-luna, gpt-6.2-astra, or gpt-6.3-astra. Reads OPENAI_API_KEY only and sends one request to the fixed https://api.openai.com/v1/responses endpoint; API usage is billed separately from ChatGPT/Codex. No custom endpoints are supported.\n"
        } else {
            "OpenAI API provider: disabled in this build. Build with --features openai-api to enable; it reads OPENAI_API_KEY only, uses the fixed api.openai.com Responses endpoint, and is billed separately from ChatGPT/Codex.\n"
        });
    }
    sections.extend([PROFILE, RESULTS]);
    sections.join("\n")
}
