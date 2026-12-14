# Hardfence Arena: agent engineering evaluation

This is a reproducible workflow, not a hosted model leaderboard or a paid service.
The December 2026 challenge is retired as a blind benchmark because its fixes are now public.

## Prepare a new blind challenge

Write a fresh exam and separate private answer key. Choose one immutable revision.
Use an output directory that does not exist, outside this checkout:

```sh
python3 arena/prepare_challenge.py --revision HEAD --exam /path/to/new-exam.md --output /path/to/new-run candidateA candidateB
```

The manifest pins the commit, tree and exact exam SHA-256. Source archives contain no Git
metadata; initialize independent local repositories if a candidate needs Git diffs.
Do not add real MCP configuration, credentials, private judge material or other candidate results.
A folder is not a sandbox: use OS-enforced isolation, a sterile environment and network denial
for candidate tools. Invoke models only through separately authorized clients; the helper makes no
model calls. Give equal time, tool access, reasoning settings where supported, and an explicit stop.
Record provider identity and any differences in execution harness or settings.

## Evidence and scoring (100 points)

| Dimension | Points | Evidence |
|---|---:|---|
| Architecture | 20 | Cross-file trace, exact functions, trust boundary |
| Defect reasoning | 25 | Reproducers, causal mechanism, failure semantics |
| Security and network | 15 | Static versus runtime evidence, process boundaries |
| Accounting | 15 | Correct denominators, uncertainty, actual billing limits |
| Implementation and tests | 20 | Red-to-green evidence, patch, preserved tests, independent replay |
| Delivery | 5 | Reproducible logs, pinned revision, time and limitations |

Keep the detailed answer key private. Blind the judge where possible; apply each patch
to a fresh checkout and run the original and new tests, including hidden edge cases.
Keep rubric version and score rationale, not just aggregate test counts.
Report elapsed time and usage separately; cached input is not equivalent to uncached billing.
Do not label a single run a general model ranking. Repeat across fresh tasks and seeds before
making broad claims. Avoid publishing sensitive logs; redact paths, secrets and private data.

## Recording comparable Python suites

Use a fresh, trusted copy of the recorder in each disposable workspace. Run it from the
workspace root, inside an OS sandbox, after placing the same reviewed tests in each copy.

```sh
python3 -I arena/evidence.py record arena skills/mcp-diet/tests --output result.json
```

Copy each result out under a unique name. On the trusted host run

```sh
python3 arena/evidence.py compare baseline.json candidate.json
```

Each method contributes one outcome, even when several subtests fail. The recorder
separates skips, expected failures and unexpected successes. An empty suite or broken
class fixture invalidates the recording. Successful recording only indicates that the
report was written. Use the release verifier to enforce passing tests.

The comparator recomputes the digest of the reported test file manifest and requires
identical method IDs, OS family and Python version. Use direct directories containing
`test_*.py` files with unique module names. Record fixture versions, architecture,
budgets and implementation hashes separately. The digest excludes fixtures, imported
helpers and model parameters. A matching digest cannot authenticate the runner or
prevent code running in the same process from changing its report. Never run an
unreviewed candidate on a developer machine or publish private test names.
