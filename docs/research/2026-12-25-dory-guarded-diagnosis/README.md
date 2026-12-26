# Guarded pilot offline diagnosis

The saved pytest run finished at the 24-call limit. Its patch parsed but referenced `np`, which was absent from the module imports. The official grader reported a NameError in `_pytest/compat.py`. The saved SymPy run used 20 reads and four replacements, including nine repeated actions, and never finished. No syntax feedback fired in either run. These observations do not establish why the model repeated reads.

`diagnose.py GUARDED_DIR BASELINE_DIR` replays a narrow symbol-table check on the saved one-line pytest replacement and a control drawn from the saved Luna patch. It identifies `np` and accepts the identity-expression control. It reads traces and patches without executing them. The check is a diagnostic, not a general Python validator. It does not resolve dynamic globals or establish semantic correctness.

The distinct next check would test whether a bounded, conservative unbound-name diagnostic supplies useful feedback before a patch is accepted. Its effect on repairs and call exhaustion is unmeasured. No inference was run for this diagnosis.
