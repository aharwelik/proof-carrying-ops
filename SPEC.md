# Proof-Carrying Operations -- Conformance Specification

Version 1.0

This document defines the receipt format and the rules `pco.evaluate` applies.
It is intentionally small and machine-checkable.

## 1. Receipt

A receipt is a JSON object. Required top-level fields:

| field | type | rule |
| --- | --- | --- |
| `operation` | string | non-empty; a human-readable description of the change |
| `domain` | string | one of `code`, `network`, `intune`, `other` |
| `identity` | array of string | see 2 |
| `blast_radius` | object | see 3 |
| `rollback` | object | see 4 |
| `verification` | object | see 5 |

`spec_version` is recommended and should equal `"1.0"`.

## 2. identity (Invariant 1: Identity Normalization)

- MUST be a non-empty array.
- Each element MUST be a non-empty string.
- Each element MUST be canonical: equal to its own `strip()` (no surrounding whitespace).
- No element may be a placeholder. The reserved placeholders are, case-insensitively: `unknown`, `todo`, `n/a`, `none`, `?`.

Rationale: comparison operations (conflict detection, de-duplication, drift) are only sound over a canonical identifier space. An un-normalized or guessed identity is treated as the absence of identity.

A normalized identifier is domain-specific but always canonical. Examples:

- code: `path/to/file.py::symbol`
- network: `device:interface` or `device:acl:NAME`
- intune: the Settings Catalog setting id, for example `device_vendor_msft_policy_config_...`

## 3. blast_radius

An object with:

| field | type | rule |
| --- | --- | --- |
| `scope` | string | one of `none`, `local`, `module`, `service`, `global` |
| `severity` | string | one of `info`, `low`, `medium`, `high`, `critical` |
| `count` | integer | `>= 0`; booleans are rejected |
| `factors` | array of string | optional; the reasons behind the estimate |

## 4. rollback (Invariant 2: Reversibility)

An object with:

| field | type | rule |
| --- | --- | --- |
| `reversible` | boolean | required |
| `plan` | array of string | MUST be non-empty when `reversible` is `true` |
| `method` | string | optional; for example `git`, `graph-restore`, `config-replace` |

If `reversible` is not `true`, the change is quarantined. An irreversible
operation can be proposed but cannot be trustworthy.

## 5. verification

An object with:

| field | type | rule |
| --- | --- | --- |
| `passed` | boolean | MUST be `true` |
| `checks` | array of object | non-empty; at least one with `result == "pass"`, none with `result == "fail"` |

Each check object:

| field | type | rule |
| --- | --- | --- |
| `name` | string | recommended |
| `result` | string | one of `pass`, `fail` |
| `evidence` | string | recommended; the command output, count, or artifact reference |

Verification encodes "show evidence, do not assert". A receipt whose checks are
empty, or contain any failure, is quarantined.

## 6. Verdict

`pco.evaluate(receipt)` returns a verdict:

```json
{
  "spec_version": "1.0",
  "status": "trustworthy" | "quarantined",
  "trustworthy": true | false,
  "reasons": ["<unmet requirement>", "..."]
}
```

`trustworthy` is `true` if and only if `reasons` is empty. The CLI exits `0`
for trustworthy, `1` for quarantined, `2` for usage or parse errors.
