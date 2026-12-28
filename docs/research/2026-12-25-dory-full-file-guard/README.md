# Full-file syntax guard replay

The replay copies two base files from newly created, never-started containers using the existing pinned local images. It forbids image pulls and networking. The copied Git blob IDs must match the saved patch preimages. Each arm's patch is applied independently, and its resulting blob ID must match the saved patch postimage. Temporary files and owned containers are removed.

The shared guard reports the unmatched parenthesis at line 79 in the Dory pytest file and accepts the Luna pytest file. It accepts both identical SymPy files. Both clean base files also pass. A syntactically valid but incorrect synthetic function passes, demonstrating a false negative for behavioral errors. An invalid synthetic function is rejected.

Run `python -B replay.py PILOT_DIRECTORY` with Docker, Git and the pinned images already available locally. The guard's bounded feedback and 24-action limits are covered by the adjacent syntax-guard replay. No repository code is executed, no model is called and no repair is changed.

This confirms the guard's behavior on the saved files. It cannot establish how a model would respond to feedback or detect a valid but incorrect implementation. A future live comparison would require explicit compute authorization and fresh frozen development cases.
