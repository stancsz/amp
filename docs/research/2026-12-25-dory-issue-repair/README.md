# Dory and Luna issue repair pilot

This exploratory paired pilot tests real repository repairs through AMP. It uses three public SWE-bench Verified issues, with one each from Flask, SymPy and pytest. The two arms share the task prompt, tool implementation, action budget and test environment. This is a small development sample and cannot establish general parity.

## Protocol

The pinned dataset revision, image digests, frozen source hashes, limits and pre-inference control result are recorded in [protocol.json](protocol.json). The models are local Dory via the AMP Ollama provider and Luna via the AMP Codex provider. Each arm receives the issue statement and base checkout. Reference patches and hidden tests stay in the separate grader. Tools allow file inspection, literal edits, targeted tests and completion. Each issue has at most 24 model calls with a 120-second per-call timeout. The containers have no network, dropped capabilities, no host credential mounts, and CPU, memory and process limits.

Selection was hash-ranked within three repositories. A fourth initially selected Requests case was excluded before inference because its gold-control test depended on failing external HTTP/TLS access. The final three gold controls passed with network disabled. The 15 separately selected confirmation cases remain unused. The prior BFCL confirmation set is also untouched.

Official grading uses SWE-bench 4.1.0. The Windows wrapper supplies a no-op Unix descriptor limit and preserves LF on files written for Linux containers. It also applies container isolation and disables package-index access. These adaptations do not change the official resolution criteria. Gold-control and model grading run separately from agent inference.

## Reproduction

Install the pinned SWE-bench version in a private environment and obtain the pinned public dataset and the image digests listed in the protocol. Keep full issue packets, generated patches and traces outside the repository. The scripts require a locally built AMP executable, a configured Codex subscription and the local Dory adapter. Never run live inference in CI.

Run `select_cases.py` with the pinned parquet to replay selection. The model runner is `repair.py --help`. It requires an explicit `--execute` and creates new trace and work outputs. Use `prepare_scores.py --help` to verify packets and assemble private predictions. Run `grade_windows.py --help` in the SWE-bench environment for each arm, then copy the official per-case reports into arm-named directories for `summarize_scores.py --help`. Run `python -B test_repair.py` for offline checks.

## Interpretation

Measured results and per-case accounting appear in results.json (local evidence: `results.json`). Elapsed time measures AMP inference calls including process overhead, excluding tool execution, validation, container startup and grading. Repeated actions count identical action objects within an issue. Tool errors count returned tool errors. These are scaffold-assisted results, not unaided model performance. No provider token or monetary cost is inferred from elapsed time.

Both arms resolved 2 of 3 issues. Both resolved Flask and pytest, and both produced empty SymPy patches. The official grader reported no errors. Dory used 55 calls, 11 repeated actions and 15 tool errors in 476.909 seconds of inference. Luna used 62 calls, 25 repeated actions and 26 tool errors in 410.339 seconds. Dory took about 16% longer in this sample. All 117 calls had verified receipts.

Three cases provide insufficient evidence for a parity claim. The SymPy failure in both arms also limits the information gained from equal scores. The sample was selected by repository and hash rank, so it does not represent the entire benchmark. The 15 confirmation IDs were untouched at pilot completion and were subsequently evaluated in the [separate confirmation](../2026-12-25-dory-issue-confirmation/README.md).

The dataset is [SWE-bench Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a). The [official evaluation guide](https://www.swebench.com/SWE-bench/guides/evaluation/) describes the grading protocol.

