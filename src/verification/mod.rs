mod artifact;
mod outcomes;
mod tests;
use serde_json::{Value, json};
type Check = Result<Value, &'static str>;

fn inspect(args: &[String]) -> Check {
    let [kind, flag, path] = args else {
        return Err("invalid_arguments");
    };
    if flag != "--request" || !matches!(kind.as_str(), "artifact" | "tests" | "outcomes") {
        return Err("invalid_arguments");
    }
    let data = crate::read_input(path, crate::LIMIT)?;
    if kind == "outcomes" {
        outcomes::check(&data)
    } else if kind == "artifact" {
        artifact::check(&data)
    } else {
        tests::check(&data)
    }
}
pub fn run(args: &[String]) -> u8 {
    let result = inspect(args).unwrap_or_else(|reason| json!({"status":"invalid","reason":reason}));
    println!("{result}");
    match result["status"].as_str() {
        Some("verified") => 0,
        Some("failed") => 1,
        _ => 2,
    }
}
