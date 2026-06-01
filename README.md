![proof-carrying-ops banner](assets/banner.svg)

# proof-carrying-ops

**A trust model and reference gate for agentic change. Before an AI agent's edit to your code, your network, or your Intune tenant counts as "done", it must carry a receipt that proves what it touched, how far it reaches, and how to undo it -- and the receipt must pass a check the agent did not grade itself.**

[![ci](https://github.com/aharwelik/proof-carrying-ops/actions/workflows/ci.yml/badge.svg)](https://github.com/aharwelik/proof-carrying-ops/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](#design)

Keywords: agentic AI safety, AI coding agent verification, LLM guardrails, rollback, blast radius, change management, Claude Opus 4.8, OpenAI Codex, proof-carrying code, agent operations, DevSecOps.

---

## The problem

Autonomous coding and operations agents stop when the work *looks* done. "Looks done" is the only signal a model has unless you give it one it can read. Anthropic's own Claude Code guidance puts it plainly: *"If you can't verify it, don't ship it."* OpenAI says the same about Codex: review and validate all agent-generated code before integration.

That advice is correct and almost never enforced, because enforcement needs a definition of "verified" that a machine can check. Three failure classes recur across domains:

1. **Hallucinated identity.** The agent references a function, a CLI command, or a policy setting that does not exist, or names the same thing two different ways so conflicts go undetected. Roughly a third of erroneous LLM code is incorrect API usage (invoking non-existent APIs or misusing arguments).
2. **Unbounded blast radius.** A one-line request becomes a 200-file change, an ACL that permits `any any`, or a policy assigned to every device, with nothing measuring the reach before it lands.
3. **Irreversible action.** The change ships with no way back. In endpoint management this is the well-known "no undo button" problem.

## The model

A **Proof-Carrying Operation** is a change that ships with a *receipt* declaring four things, and the receipt is **trustworthy** only if it satisfies two invariants.

| Declaration | Meaning |
| --- | --- |
| `identity` | the normalized, canonical set of things the change touches |
| `blast_radius` | a bounded estimate of reach (scope, count, severity) |
| `rollback` | a concrete, reversible plan to undo the change |
| `verification` | evidence: checks that were run and their results |

**Invariant 1 -- Identity Normalization.** You cannot conflict-check, de-duplicate, or compare changes until their identities are canonical. A placeholder (`unknown`, `todo`), an empty list, or a non-canonical string is treated as *no identity* and quarantines the change.

**Invariant 2 -- Reversibility.** A change is trustworthy only if it carries a non-empty rollback plan and a verification that actually passed. Irreversible or unverified changes may be *proposed*, but they are *quarantined*, never silently accepted.

This generalizes the "give the agent a check it can run, and have a fresh model grade it" pattern from a code-only tip into a domain-independent contract.

## Install

No dependencies. Python 3.10+.

```bash
git clone https://github.com/aharwelik/proof-carrying-ops
cd proof-carrying-ops
```

## Use it as a gate

```bash
# trustworthy receipt -> exit 0
python -m pco verify examples/receipt.good.json

# quarantined receipt -> exit 1, with the unmet requirements on stderr
python -m pco verify examples/receipt.quarantined.json

# read from stdin (pipe a tool's output straight in)
your-agent-tool --emit-receipt | python -m pco verify -
```

Exit codes: `0` trustworthy, `1` quarantined, `2` usage or parse error. That makes `pco` usable as a CI step, a pre-commit hook, or a Claude Code Stop hook that blocks a turn from ending until the receipt passes.

## Use it as a library

```python
from pco import evaluate, make_receipt

receipt = make_receipt(
    operation="add OAuth callback handler",
    domain="code",
    identity=["src/auth/oauth.py::handle_callback"],
    scope="module", severity="medium", count=3,
    rollback_plan=["git revert 9f1c2ab"],
    checks=[{"name": "unit tests", "result": "pass", "evidence": "12 passed"}],
)

verdict = evaluate(receipt)
print(verdict.status)        # "trustworthy"
print(verdict.reasons)       # []
```

## Receipt schema

See [SPEC.md](SPEC.md) for the full conformance specification and [WHITEPAPER.md](WHITEPAPER.md) for the theory, the two invariants stated precisely, and the failure-class analysis.

## The suite

`proof-carrying-ops` is the hub of a family of tools that each emit PCO receipts for a specific domain:

- **import-sentinel** -- catches hallucinated and typosquatted imports (identity, code).
- **blast-radius** -- scores the reach of an AI-generated diff (blast radius, code).
- **repo-map** -- a compact symbol index so agents stop blind-grepping (identity, code).
- **netguard-config** -- validates AI-generated network device configs and emits rollback (network).
- **subnet-sanity** -- addressing and overlap validation for network plans (network).
- **intune-conflict-detector** -- normalizes setting identity to find true Intune policy conflicts (Intune).
- **intune-drift-sentry** -- semantic policy diff with rollback plans for Intune (Intune).
- **codex-claude-router** -- routes a backlog into Codex (volume) and Claude Opus 4.8 (depth) lanes.
- **claude-ops-agents** -- Claude Code subagents that produce, not just assert, these receipts.

## Design

Dependency-free, standard library only, so the gate has no supply chain of its own. Tested on Python 3.10 through 3.13. A no-emoji guard runs in CI.

## Author

Anthony Harwelik -- aharwelik@gmail.com -- https://github.com/aharwelik

## License

MIT. See [LICENSE](LICENSE).
