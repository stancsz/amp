#[test]
fn identifies_pre_alpha() {
    let output = std::process::Command::new(env!("CARGO_BIN_EXE_babyastra"))
        .output()
        .unwrap();
    assert!(output.status.success());
    assert!(
        String::from_utf8(output.stdout)
            .unwrap()
            .contains("Inference is unavailable")
    );
}
