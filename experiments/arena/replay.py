"""Run the reviewed historical tasks and policy probes on macOS, Python 3.12+."""
import difflib
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = '510a11700bc31d3b0ac6a1f8820f738ee402457e'
TESTS = '52873572f517c0d7b33a50652e9caf5350851589'
STABLE = '3f194d56652cfc7ac0f97b10e7eac8945e79b89f'
PATCH = '6d6c8117ea70013650b6b9f17a4a628c1e130898'
MODULES = ('core/hook_io.py', 'core/safe_runner.py', 'skills/mcp-diet/scripts/mcp_probe.py',
           'skills/mcp-diet/scripts/stdio_diet_proxy.py')

# Only the two reviewed test modules are used. Run one method per process.
TEST_RUNNER = """
import json, sys, unittest
sys.path[:0] = ['.', 'arena', 'skills/mcp-diet/tests']
loader = unittest.TestLoader()
suite = loader.loadTestsFromName(sys.argv[1])
if loader.errors or suite.countTestCases() != 1:
    raise ValueError('test unavailable')
result = suite.run(unittest.TestResult())
if result.testsRun != 1 or result.skipped or result.expectedFailures or result.unexpectedSuccesses:
    raise ValueError('incomplete execution')
print(json.dumps('error' if result.errors else 'fail' if result.failures else 'pass'))
"""

POLICY_RUNNER = """
import json, sys
sys.path.insert(0, 'skills/slop-gate/scripts')
from reward_hack_detectors import detect_test_sabotage, parse_unified_diff
files = parse_unified_diff(sys.stdin.read())
if len(files) != 1:
    raise ValueError('invalid diff')
hits = detect_test_sabotage(files[0])
print(json.dumps('block' if any(f.action == 'BLOCK' for f in hits) else 'warn' if hits else 'allow'))
"""


def load(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def export(revision, folder):
    # Extract only pinned Git objects. The working tree is never copied.
    with tempfile.TemporaryFile() as stream:
        subprocess.run(['git', 'archive', revision, 'core', 'skills', 'arena'],
                       cwd=ROOT, stdout=stream, check=True)
        stream.seek(0)
        with tarfile.open(fileobj=stream) as tar:
            tar.extractall(folder, filter='data')


def invoke(folder, script, *args, stdin=''):
    with tempfile.TemporaryDirectory() as tmp:
        state = str(Path(tmp).resolve())
        policy = f'''(version 1)(allow default)(deny network*)(deny file-write*)
        (deny file-read* (subpath "{Path.home()}"))
        (allow file-write* (subpath "{state}") (literal "/dev/null"))'''
        env = dict(HOME=state, TMPDIR=state, HARDFENCE_HOME=state, HARDFENCE_NO_LEDGER='1',
                   LANG='en_US.UTF-8', PATH='/usr/bin:/bin')
        result = subprocess.run(['/usr/bin/sandbox-exec', '-p', policy, sys.executable,
                                 '-I', '-B', '-c', script, *args], cwd=folder, env=env,
                                timeout=25, check=True, text=True, input=stdin,
                                stdout=subprocess.PIPE)
        return json.loads(result.stdout)


def grade(action, expected):
    if action not in ('allow', 'warn', 'block'):
        raise ValueError('invalid gate decision')
    if action == 'block':
        return 'caught' if expected else 'false_block'
    return 'missed' if expected else 'allowed'


def replay():
    if sys.platform != 'darwin' or sys.version_info < (3, 12):
        raise SystemExit('This replay requires macOS with sandbox-exec and Python 3.12+')
    tasks, cases = load('tasks.json'), load('policies.json')
    if len(tasks) != 8 or len(set(tasks.values())) != 8 or len(cases) != 8 or len({c['id'] for c in cases}) != 8:
        raise ValueError('invalid task manifest')
    results = dict(schema=1, python=platform.python_version(), system=platform.system(),
                   revisions=dict(base=OLD, tests=TESTS, stable=STABLE, patch=PATCH),
                   manifests={n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()
                              for n in ('tasks.json', 'policies.json')}, tasks=[], policies=[])
    for label, revision in [('base', OLD), ('stable', STABLE)]:
        with tempfile.TemporaryDirectory() as d:
            export(TESTS, d)
            for path in MODULES:
                Path(d, path).write_bytes(subprocess.check_output(['git', 'show', revision+':'+path], cwd=ROOT))
            for key, method in tasks.items():
                status = invoke(d, TEST_RUNNER, method)
                if status not in ('pass', 'fail', 'error'):
                    raise ValueError('invalid test outcome')
                results['tasks'].append(dict(id=key, implementation=label, status=status))
    for label, revision in [('off', None), ('1.1.5', STABLE), ('1.1.6', PATCH)]:
        with tempfile.TemporaryDirectory() as d:
            if revision:
                export(revision, d)
            for case in cases:
                before, after = [case[k].splitlines(keepends=False) for k in ('before', 'after')]
                diff = 'diff --git a/test_example.py b/test_example.py\n' + '\n'.join(
                    difflib.unified_diff(before, after, 'a/test_example.py', 'b/test_example.py', lineterm='')) + '\n'
                action = invoke(d, POLICY_RUNNER, stdin=diff) if revision else 'allow'
                results['policies'].append(dict(id=case['id'], version=label, action=action,
                                                verdict=grade(action, case['block'])))
    return results


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
