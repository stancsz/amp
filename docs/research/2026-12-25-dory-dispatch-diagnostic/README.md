# Offline dispatch diagnostic

This read-only tool classifies the saved atomic pilot traces. Run
`python -B diagnose.py TRACE_ROOT` and `python -B test_diagnose.py`.
It does not dispatch or change the frozen runner.

The Luna final dispatch has exit code 5, outcome failed, one dispatch,
and no served model. The runner did not retain stderr or a more specific
provider diagnostic, so the cause cannot be established. No retry was made.
The preceding 12 JSON parse failures include nine concatenated-object outputs
and three other invalid outputs. The parser rejected these before tool execution.

Dory made ten list, three search and eleven read calls. The first nine list calls
used outside-repository paths and were rejected. After finding the root it
only searched and read. It never proposed a replacement or finish. The saved
patch is empty. These observations do not establish why the model selected
those actions. Atomic syntax validation was never reached.

A future separately authorized runner could retain a sanitized transport
failure category and give explicit one-action JSON feedback. Neither change
has been tested live here. Do not infer a model quality comparison from this
incomplete pair.
