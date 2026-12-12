# Hardfence Arena · replay 01

Run from a full clone on macOS with Python 3.12 or later and /usr/bin/sandbox-exec.
Use an interpreter installed outside the home directory. No package installation or model access is needed.

```sh
python3.12 experiments/arena/replay.py > /tmp/hardfence-replay.json
diff -u docs/arena/results.json /tmp/hardfence-replay.json
```

The recorded run used Python 3.12.15. Other patch versions can change the Python metadata.
Only compare a run that exited successfully. If the historical Git objects are missing,
fetch full history before trying again.

## Repository cases

Eight tests selected retrospectively from commit 5287357 exercise known bugs.
Each runs in a fresh process against the same test tree. Only the four implementation
files listed in MODULES are replaced using Git objects from 510a117 or 3f194d5.
These cases are deliberately failure-enriched. They do not estimate a general success rate.
An error denotes an exception during the test. Missing tests, skips, timeouts and setup
failures invalidate the run.

## Rule cases

Eight labeled synthetic Python changes exercise a single detector. The parent retains
the labels and scores actions. With the detector disabled, the policy simply allows every
change. For each enabled version only the diff is sent to its process. A warning allows
the change. Four cases should be blocked and four should be allowed. The examples were
used to refine the rule. They are regression checks, with no hidden holdout.

## Limits

The parent verifies outcomes and uses separate temporary directories, network denial,
restricted writes and a minimal child environment. Tests and implementations execute
together within the child. The launcher is only for the pinned, reviewed Git objects.
It cannot authenticate a hostile process or make arbitrary agent code safe to run.
No model requests, production billing logs, personal paths or private agent transcripts
are part of the public dataset.

## Site

Run `python3 experiments/arena/render.py` to regenerate the static English and Chinese
reports from the checked-in JSON. Results are published only through a reviewed commit.
