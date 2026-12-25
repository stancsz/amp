# AMP Delivery Gate

Run `python -B scripts/delivery_gate.py` from the skill directory with one JSON object on stdin. The script checks the supplied account. The worker must independently verify scope, evidence, authority and route history. Never feed private logs or credentials. No global hook is required.

```json
{"required":["checkout","retry"],"outcomes":{"checkout":{"state":"paused","evidence":"User paused checkout","unlock":"User resumes checkout"},"retry":{"state":"ready","authorized":true,"next":"Replay signed fixture and verify one credit"}}}
```

List every requested outcome once, in priority order. Split independent substeps. Preserve actual failed alternatives per cause across handoffs. A second route needs a distinct prediction. Reopen exhausted work only on changed evidence or authority.

- CONTINUE (1) means execute the first ready action now. Repeat the audit afterwards. The example returns CONTINUE even though checkout is paused.
- COMPLETE (0) requires every row to look like `{"state":"verified","current":true,"evidence":"Build 12 retained best time after restart"}`. Check the actual build and all required tests.
- HOLD (0) leaves work unfinished. Each unresolved row needs evidence and an unlock. Use paused for a scoped stop, permission for a separate required grant, input for a missing device, preference for a user-only choice or running for a healthy job with its next checkpoint. Monitor running work. Group genuine questions once.
- For exhausted use `{"state":"exhausted","routes":["Detector A missed hands","Detector B missed hands"],"evidence":"Both below required recall","unlock":"New authorized detector"}`. With fewer than two routes explain why_no_route. Never retry just to fill the count.
- STOP (0) with `{"stop":true}` represents an explicit whole-task stop. Obey it immediately even if the script cannot run.
- REASSESS (2) means correct incomplete or stale evidence before deciding. Never infer completion from the exit code alone.
