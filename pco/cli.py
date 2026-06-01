#!/usr/bin/env python3
"""Command line interface for proof-carrying-ops.

    python -m pco verify <receipt.json>     # evaluate one receipt
    python -m pco verify -                  # read a receipt from stdin
    cat r.json | python -m pco verify -

Exit code is 0 when the receipt is trustworthy, 1 when it is quarantined,
and 2 on a usage or parse error. This makes pco usable as a deterministic
gate in CI, pre-commit hooks, or a Claude Code Stop hook.
"""
from __future__ import annotations

import json
import sys

from . import evaluate, SPEC_VERSION


def _load(path: str) -> dict:
    if path == "-":
        return json.loads(sys.stdin.read())
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in {"-h", "--help"}:
        print(__doc__)
        return 2
    if argv[0] == "version":
        print(f"proof-carrying-ops spec {SPEC_VERSION}")
        return 0
    if argv[0] != "verify" or len(argv) != 2:
        print(__doc__)
        return 2

    try:
        receipt = _load(argv[1])
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: could not read receipt: {exc}", file=sys.stderr)
        return 2

    verdict = evaluate(receipt)
    print(json.dumps(verdict.to_dict(), indent=2))
    if not verdict.trustworthy:
        print("\nquarantined. unmet requirements:", file=sys.stderr)
        for r in verdict.reasons:
            print(f"  - {r}", file=sys.stderr)
        return 1
    print("\ntrustworthy: receipt satisfies the proof-carrying operations model.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
