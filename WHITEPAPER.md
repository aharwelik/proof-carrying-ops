# Proof-Carrying Operations: Identity Normalization and the Reversibility Invariant for Agentic Change

Anthony Harwelik. Version 1.0, June 2026.

## Abstract

Autonomous agents now write code, generate network device configurations, and
propose endpoint-management policy. The blocking problem is not capability; it
is *trust at the moment of acceptance*. An agent halts when its work looks
finished, and "looks finished" is the only signal it has unless we supply one it
can read. This paper proposes a small, domain-independent contract for that
signal. A change is a **Proof-Carrying Operation** when it ships with a receipt
declaring its normalized identity, its blast radius, its rollback plan, and its
verification evidence, and the receipt is accepted only if it satisfies two
invariants: Identity Normalization and Reversibility. The contribution is not a
new model or a new agent; it is a *constraint* that turns three recurring,
cross-domain failure modes into deterministic, machine-checkable gate
conditions. A 200-line, dependency-free reference implementation accompanies the
paper, along with a family of domain tools that emit conforming receipts.

This is a design and architecture paper. It does not report a controlled
empirical study; its claims about failure frequency are drawn from the cited
literature and vendor guidance, and its contribution is the contract and its
reference gate, not a measured reduction in incidents.

## 1. The trust gap

Three independent communities arrived at the same warning in 2025 and 2026.

- Anthropic's Claude Code guidance: give the agent a check it can run, have it
  *show evidence rather than assert success*, and add an independent reviewer in
  a fresh context so "the agent doing the work isn't the one grading it." The
  failure pattern it names is the *trust-then-verify gap*: a plausible-looking
  implementation that does not handle edge cases. Its rule: if you cannot verify
  it, do not ship it.
- OpenAI's Codex guidance: it remains essential to manually review and validate
  all agent-generated code before integration and execution.
- Cisco DevNet's guidance for network engineers: LLMs produce output that is
  syntactically and semantically plausible but disconnected from reality
  (wrong subnet masks, non-existent CLI commands); always analyze output before
  applying it to devices.

Each warning is sound and each is, in practice, advisory. Advice does not gate
anything. To gate, we need a definition of "verified" precise enough for a
program to decide, and general enough to cover code, network, and endpoint
management at once. That definition is the subject of this paper.

## 2. Three failure classes

We observe that the dangerous failures of agentic change reduce to three
classes, each independent of domain.

**F1. Hallucinated identity.** The agent names something that does not exist, or
names one thing two ways. In code this is API hallucination; recent analysis
attributes roughly 31.7 percent of erroneous LLM code to incorrect API usage,
and the slopsquatting supply-chain attack weaponizes the package names models
tend to invent. In networking it is a non-existent CLI keyword. In Intune it is
the fact that the same setting is labeled differently across policy types, so a
real conflict is invisible until identities are reconciled.

**F2. Unbounded blast radius.** The reach of a change is not estimated before it
is accepted. A rename touches 200 files; an ACL ends in `permit ip any any`; a
policy is assigned to all devices. The request was small; the radius was not.

**F3. Irreversible action.** The change carries no way back. Endpoint management
practitioners call this the "no undo button" problem; third-party tools sell
the missing rollback. The same gap exists in network changes applied without a
saved running-config and in code merged without a revertable commit.

## 3. The model

A Proof-Carrying Operation answers each failure class with a required field.

```
receipt := {
  operation,                       # what is being done
  domain,                          # code | network | intune | other
  identity     -> answers F1,      # normalized, canonical ids touched
  blast_radius -> answers F2,      # scope, count, severity
  rollback     -> answers F3,      # reversible plan
  verification                     # evidence, not assertion
}
```

The receipt is *trustworthy* only under two invariants.

### 3.1 Invariant 1: Identity Normalization

> No comparison over identities is sound until those identities are canonical.

Conflict detection, de-duplication, drift analysis, and "have I seen this
before" all reduce to equality and set operations over identifiers. If the
identifier space is not canonical, equality is unreliable in both directions:
two names for one object defeat conflict detection (false negative), and one
name rendered two ways defeats de-duplication (false positive). The invariant
makes the precondition explicit and *fails closed*: an empty identity, a
placeholder (`unknown`, `todo`), or a non-canonical string is treated as the
absence of identity and quarantines the change.

This is why every domain tool in the suite begins with a normalization step:
`repo-map` canonicalizes code symbols to `file::symbol`, `intune-conflict-detector`
canonicalizes to Settings Catalog ids, `netguard-config` canonicalizes to
`device:interface`. Normalization is not a detail of each tool; it is the shared
precondition that makes the tools' comparisons mean anything.

### 3.2 Invariant 2: Reversibility

> A change is trustworthy only if it can be undone and was actually checked.

Reversibility binds two requirements that are weak alone. A rollback plan with
no verification proves nothing about the forward change; verification with no
rollback leaves you stuck when verification was wrong. Requiring both, and
requiring the verification to *carry evidence* (a check name and result, not a
boolean the agent set), encodes the "show, do not assert" and "fresh grader"
practices as data. An irreversible operation is not forbidden -- some changes
genuinely cannot be reversed -- but it cannot be *trustworthy*; it must surface
for human acceptance rather than pass silently.

## 4. Why a contract, not a smarter model

Better models reduce the *rate* of F1 through F3 but cannot drive it to zero,
and the cost of a single unguarded F3 (an irreversible global change) is not
proportional to the model's average quality. A contract changes the structure of
the problem from "trust the output" to "verify the receipt", which is decidable,
auditable, and model-independent. The same receipt that gates a weak model gates
a strong one; the gate does not need upgrading when the model does.

The contract is also *composable with* model improvements rather than competing
with them. A stronger agent produces better receipts (tighter blast-radius
estimates, real rollback plans, passing checks) and clears the gate more often.
The gate simply refuses to call unfinished work finished.

## 5. Conformance and the reference gate

The reference implementation (`pco`) is one evaluation function and a CLI. It is
dependency-free by design: a trust gate must not introduce a supply chain of its
own. The CLI's exit codes (`0` trustworthy, `1` quarantined, `2` error) let it
drop into the three enforcement points Claude Code documents -- a one-shot
prompt check, a `/goal` evaluator, and a Stop hook -- and into ordinary CI and
pre-commit. See SPEC.md for the field rules.

## 6. Limitations and honest boundaries

- The gate checks the *shape and self-consistency* of a receipt, not the
  *truthfulness* of its contents. A tool can lie in a receipt. The defense is
  that the domain tools compute the fields from real artifacts (a parsed diff, a
  Graph export, a config file) and attach evidence, and that an independent
  reviewer can re-derive the fields. The gate raises the cost of a convincing
  lie; it does not make one impossible.
- Blast-radius severity is an estimate. The model standardizes the vocabulary
  and forces the estimate to exist; it does not guarantee calibration.
- Identity normalization is only as good as each domain's canonicalizer. The
  invariant localizes the risk to one auditable step per domain.
- This paper argues from cited failure rates and vendor guidance, not from a new
  experiment. Treat the percentages as context, not as results of this work.

## 7. Conclusion

The barrier to walking away from an agent is not the agent's intelligence; it is
the absence of a definition of "done" that a machine can enforce across domains.
Proof-Carrying Operations supplies one: declare identity, blast radius,
rollback, and verification; accept only what is normalized and reversible.
Everything else in this suite is an application of that one idea to a specific
domain.

## References

1. Anthropic. Best practices for Claude Code. code.claude.com/docs, 2026.
2. Anthropic. Building agents with the Claude Agent SDK. claude.com/blog, 2026.
3. OpenAI. Codex documentation and changelog. developers.openai.com/codex, 2026.
4. Towards Mitigating API Hallucination in Code Generated by LLMs with
   Hierarchical Dependency Aware (MARIN). arXiv:2505.05057, 2025.
5. Trend Micro. Slopsquatting: When AI Agents Hallucinate Malicious Packages, 2025.
6. Cisco DevNet. Prompt guide for network and infrastructure engineers, 2026.
7. Microsoft. Configuration as Code for Microsoft Intune; Troubleshoot policies
   and configuration profiles in Microsoft Intune. Microsoft Learn, 2024-2026.
