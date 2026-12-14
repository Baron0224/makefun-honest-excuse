#!/usr/bin/env python3
"""Self-test for the Honest Excuse entry program.

Runs main.py twice exactly as the grader does (python3 -P -s), checks the
output is byte-identical and passes the sealed gate, and exercises the
gate's negative cases against main.validate. Standard library only.
"""

import importlib.util
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "main.py")


def load_main():
    spec = importlib.util.spec_from_file_location("entry_main", MAIN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_once(out_path):
    env = dict(os.environ, ENTRY_OUTPUT=out_path)
    result = subprocess.run(
        [sys.executable, "-P", "-s", MAIN],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, f"exit {result.returncode}: {result.stderr}"
    with open(out_path, "rb") as handle:
        return handle.read()


def expect_reject(module, bad, label):
    try:
        module.validate(bad)
    except ValueError:
        return
    raise AssertionError(f"validate accepted {label}: {bad!r}")


def main():
    module = load_main()

    with tempfile.TemporaryDirectory() as tmp:
        first = run_once(os.path.join(tmp, "run1", "entry.txt"))
        second = run_once(os.path.join(tmp, "run2", "entry.txt"))

    assert first == second, "two runs differ; output is not deterministic"

    text = first.decode("utf-8")  # raises unless valid UTF-8
    assert text.endswith("\n") and text.count("\n") == 1, "not a single line"
    line = text[:-1]
    assert 1 <= len(line) <= 280, f"length {len(line)} outside 1-280"
    assert line.strip(), "entry is only whitespace"
    assert line == module.select_winner(), "file does not hold the selected winner"

    # Every candidate in the pool must itself pass the gate.
    for candidate, _scores, _note in module.CANDIDATES:
        module.validate(candidate)

    # Negative cases: each must be rejected by the gate.
    expect_reject(module, "", "empty string")
    expect_reject(module, "   ", "whitespace only")
    expect_reject(module, "x" * 281, "281 characters")
    expect_reject(module, "first line\nsecond line", "two lines")
    expect_reject(module, "carriage\rreturn", "embedded carriage return")

    # Boundary cases: each must be accepted.
    module.validate("x")
    module.validate("x" * 280)

    print(f"OK: deterministic, gate-valid, {len(line)} characters")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
