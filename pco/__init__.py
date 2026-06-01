"""proof-carrying-ops (pco)

A tiny, dependency-free reference implementation of the Proof-Carrying
Operations (PCO) conformance model.

PCO is a design constraint for agentic change: before an autonomous agent's
proposed change to code, a network device, or an endpoint-management tenant is
allowed to count as "done", it must carry a receipt that declares four things,
and the receipt must satisfy two invariants.

The four declarations
    identity       the normalized set of things the change touches
    blast_radius   a bounded estimate of how far the change reaches
    rollback       a concrete, reversible plan to undo the change
    verification   evidence (checks run and their results), not assertions

The two invariants
    Identity Normalization   you cannot compare, conflict-check, or de-duplicate
                             changes until their identities are normalized to a
                             canonical form. Hallucinated or ambiguous identity
                             is treated as no identity.
    Reversibility            a change is trustworthy only if it ships with a
                             non-empty rollback plan and a verification that
                             passed. Irreversible or unverified changes are
                             quarantined, never silently accepted.

This module evaluates a receipt against the model and returns a Verdict. It is
the gate the rest of the suite emits receipts for.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SPEC_VERSION = "1.0"

DOMAINS = ("code", "network", "intune", "other")
SCOPES = ("none", "local", "module", "service", "global")
SEVERITIES = ("info", "low", "medium", "high", "critical")
RESULTS = ("pass", "fail")

__all__ = [
    "SPEC_VERSION",
    "DOMAINS",
    "SCOPES",
    "SEVERITIES",
    "RESULTS",
    "Verdict",
    "evaluate",
    "make_receipt",
]


@dataclass
class Verdict:
    """The outcome of evaluating a receipt.

    trustworthy is True only when the receipt satisfies every requirement of
    the PCO model. reasons lists every requirement that failed (empty when
    trustworthy). status is a human-facing label.
    """

    trustworthy: bool
    reasons: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        return "trustworthy" if self.trustworthy else "quarantined"

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_version": SPEC_VERSION,
            "status": self.status,
            "trustworthy": self.trustworthy,
            "reasons": list(self.reasons),
        }


def _require(condition: bool, reasons: list[str], message: str) -> None:
    if not condition:
        reasons.append(message)


def _check_identity(receipt: dict, reasons: list[str]) -> None:
    identity = receipt.get("identity")
    _require(isinstance(identity, list), reasons, "identity must be a list")
    if not isinstance(identity, list):
        return
    _require(len(identity) > 0, reasons, "identity must not be empty (Identity Normalization)")
    for i, item in enumerate(identity):
        _require(
            isinstance(item, str) and item.strip() != "",
            reasons,
            f"identity[{i}] must be a non-empty canonical string",
        )
        # A normalized identity is canonical: no leading/trailing whitespace and
        # no placeholder values that signal an un-normalized or guessed id.
        if isinstance(item, str):
            _require(
                item == item.strip(),
                reasons,
                f"identity[{i}] is not canonical (surrounding whitespace)",
            )
            _require(
                item.lower() not in {"unknown", "todo", "n/a", "none", "?"},
                reasons,
                f"identity[{i}] is a placeholder, not a normalized identity",
            )


def _check_blast_radius(receipt: dict, reasons: list[str]) -> None:
    br = receipt.get("blast_radius")
    _require(isinstance(br, dict), reasons, "blast_radius must be an object")
    if not isinstance(br, dict):
        return
    _require(br.get("scope") in SCOPES, reasons, f"blast_radius.scope must be one of {SCOPES}")
    _require(
        br.get("severity") in SEVERITIES,
        reasons,
        f"blast_radius.severity must be one of {SEVERITIES}",
    )
    count = br.get("count")
    _require(
        isinstance(count, int) and not isinstance(count, bool) and count >= 0,
        reasons,
        "blast_radius.count must be an integer >= 0",
    )


def _check_rollback(receipt: dict, reasons: list[str]) -> None:
    rb = receipt.get("rollback")
    _require(isinstance(rb, dict), reasons, "rollback must be an object")
    if not isinstance(rb, dict):
        return
    reversible = rb.get("reversible")
    _require(isinstance(reversible, bool), reasons, "rollback.reversible must be a boolean")
    if reversible is True:
        plan = rb.get("plan")
        _require(
            isinstance(plan, list) and len(plan) > 0,
            reasons,
            "rollback.plan must be a non-empty list when reversible is true",
        )
    else:
        # The Reversibility invariant: an irreversible change cannot be
        # trustworthy. It may still be proposed, but it is quarantined.
        reasons.append("rollback.reversible is not true (Reversibility invariant)")


def _check_verification(receipt: dict, reasons: list[str]) -> None:
    v = receipt.get("verification")
    _require(isinstance(v, dict), reasons, "verification must be an object")
    if not isinstance(v, dict):
        return
    _require(v.get("passed") is True, reasons, "verification.passed must be true (evidence, not assertion)")
    checks = v.get("checks")
    _require(isinstance(checks, list) and len(checks) > 0, reasons, "verification.checks must be a non-empty list")
    if isinstance(checks, list):
        saw_pass = False
        for i, c in enumerate(checks):
            if not isinstance(c, dict):
                reasons.append(f"verification.checks[{i}] must be an object")
                continue
            result = c.get("result")
            _require(result in RESULTS, reasons, f"verification.checks[{i}].result must be pass or fail")
            if result == "fail":
                reasons.append(f"verification.checks[{i}] failed: {c.get('name', 'unnamed')}")
            if result == "pass":
                saw_pass = True
        _require(saw_pass, reasons, "verification requires at least one passing check")


def evaluate(receipt: dict) -> Verdict:
    """Evaluate a receipt against the PCO model and return a Verdict.

    The receipt is trustworthy only if identity is normalized and non-empty,
    blast_radius is well-formed, rollback is reversible with a concrete plan,
    and verification passed with real check evidence.
    """
    reasons: list[str] = []
    if not isinstance(receipt, dict):
        return Verdict(False, ["receipt must be a JSON object"])

    domain = receipt.get("domain")
    _require(domain in DOMAINS, reasons, f"domain must be one of {DOMAINS}")
    _require(
        isinstance(receipt.get("operation"), str) and receipt.get("operation", "").strip() != "",
        reasons,
        "operation must be a non-empty string",
    )
    _check_identity(receipt, reasons)
    _check_blast_radius(receipt, reasons)
    _check_rollback(receipt, reasons)
    _check_verification(receipt, reasons)

    return Verdict(trustworthy=len(reasons) == 0, reasons=reasons)


def make_receipt(
    operation: str,
    domain: str,
    identity: list[str],
    scope: str,
    severity: str,
    count: int,
    rollback_plan: list[str],
    checks: list[dict],
    reversible: bool = True,
    rollback_method: str = "",
) -> dict:
    """Build a well-formed receipt dict. Helper for tools that emit receipts."""
    return {
        "spec_version": SPEC_VERSION,
        "operation": operation,
        "domain": domain,
        "identity": list(identity),
        "blast_radius": {"scope": scope, "severity": severity, "count": count, "factors": []},
        "rollback": {"reversible": reversible, "plan": list(rollback_plan), "method": rollback_method},
        "verification": {
            "passed": all(c.get("result") == "pass" for c in checks) and len(checks) > 0,
            "checks": list(checks),
        },
    }
