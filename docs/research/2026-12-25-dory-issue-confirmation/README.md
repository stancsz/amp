# Dory and Luna issue repair confirmation

This comparison uses the 15 previously selected SWE-bench Verified issues. The development pilot is documented separately in [issue repair](../2026-12-25-dory-issue-repair/README.md). No confirmation results were used to change the scaffold, limits or selection.

## Design

The pinned image digests, source hashes, selection and decision rule are in screening-protocol.json (local evidence: `screening-protocol.json`). protocol.json (local evidence: `protocol.json`) adds gold-control results, eligible IDs, runtime fingerprints and the private prompt digest. All 15 gold controls resolved under isolated official SWE-bench 4.1.0 grading before model inference.

Each arm uses AMP with the same issue statement, repository tools and 24-call budget. Each model call has a 120-second timeout. The local Dory adapter uses a reasoning budget of 256 tokens and an 8192-token context. The experimental AMP build adds the Dory model allowlist and routes its Ollama endpoint to loopback port 11435. The same build calls Luna through Codex. Reference patches and hidden tests stay with the grader. Each agent runs in a disposable container without network or host credential mounts, with capabilities dropped and resource limits.

The predeclared quality criterion requires the one-sided 95% conservative lower bound for Dory minus Luna resolution rate to reach -5 percentage points. It subtracts a 97.5% Clopper-Pearson upper bound on Luna-only resolutions from a 97.5% lower bound on Dory-only resolutions. This sample cannot establish general parity by itself. Infrastructure failures are reported separately, with both end-to-end and grader-complete paired views.

## Reproduction

Use the pinned public dataset revision and image digests in the protocol. Keep prompts, reference patches, generated patches and full traces in private local storage. The [pilot instructions](../2026-12-25-dory-issue-repair/README.md) describe the runtime and official Windows grader adaptation. Start the pinned llama server on loopback port 18080 and the pilot transport on 11435. Use the experimental AMP build identified by the protocol hashes.

Run `test_confirmation.py` for offline checks. The `confirmation.py` runner requires `--execute` and resumes only verified completed arms. A partial arm requires investigation and is never automatically retried. Run `score_confirmation.py prepare` to verify traces and prepare private predictions. Grade each arm separately with `grade_confirmation.py`, setting `AMP_SWE_IMAGES` to the protocol path and using the distinct run IDs in the protocol. Copy the official per-case reports into arm-named directories for `score_confirmation_v2.py summarize`. Never run live inference in CI.

The full-task wall clock includes container setup, tool execution, validation and inference. Inference time includes AMP process overhead and excludes those other steps. Grading and gold screening are outside both measurements. Repeated actions count identical action objects within an issue. Tool errors include invalid actions returned by the scaffold. Runtime hashes identify the specific experimental build and local model.

The v2 postprocessor corrects a Windows codec spelling in the frozen scorer. The original is preserved. 
eport_diagnostics.py adds a sensitivity view excluding failed inference or grading without changing the primary criterion.


## Results

Dory resolved 0/15 and Luna 3/15. The paired difference was -20 percentage points, with a conservative one-sided 95% lower bound of -48.1 points. The predeclared noninferiority criterion failed. No official grader errors occurred. Two Luna dispatches returned failed or incomplete outcomes with no served model. Their partial patches were retained and graded. Excluding those two pairs gives Dory 0/13 and Luna 3/13, with a lower bound of -53.8 points.

Dory made 360 calls, 264 repeated actions and 237 tool errors. Luna made 342 calls, 168 repeats and 171 tool errors. Dory used 777.371 seconds of inference and 847.495 seconds of full-task wall time. Luna used 2993.947 and 3042.475 seconds respectively. Faster execution did not yield comparable repairs.

The Dory errors comprise 220 missing-path reads, six missing-path creates, one missing-path replace, one missing-path list, one wrong-type list and eight failed edit matches. All 228 missing-path errors referred to the path requested by the model. Among exact-action repeats, 179 repeated an error, 84 repeated a success and one followed a success with an error. No tool execution or permission errors were recorded. These observations suggest path discovery as a possible development hypothesis. They do not establish that an intervention would improve held-out results.

[Trace analysis](trace-analysis.json) and [runtime analysis](runtime-analysis.json) compare the pilot and confirmation. A [provenance correction](runtime-provenance-correction.md) establishes identical requested server flags for the measured runs. Similar average token counts accompanied different timings. No GPU utilization trace establishes the cause of the timing change.

Run `verify_results.py --public <folder> --private <local-evidence-folder>` to independently replay packet fingerprints, verify receipts and patch hashes, compare official reports and reproduce the published scores. The post-run analysis scripts only read recorded evidence. The two failed or incomplete Luna calls have no served-model value, so their specific provider causes remain unavailable.
