# SPVS 1.5 is locked

This folder holds **SPVS 1.5 — AI Pipeline Security**, a community feedback release
(April 2026). It is frozen: the requirement text, levels, structure and identifiers in
this folder are stable and will not change. Adopters, auditors and tooling can cite
`v1.5-V#.#.#` identifiers against it with confidence that they will not move.

Do not edit files in this folder. A CI guard
([`lock-released.yaml`](../.github/workflows/lock-released.yaml)) rejects pull requests
that modify it.

**1.5 is superseded by [2.0](../2.0/).** It was published as a working draft to collect
community review of the AI and agentic pipeline controls, and that review has happened:
127 of the 291 controls in 2.0 originate here. To find where a 1.5 control now lives,
use the `source_version` and `source_req_id` columns in the
[2.0 requirements CSV](../2.0/OWASP_SPVS_2.0_-en_Requirements.csv).

Corrections and new controls target 2.0 — see [RELEASE.md](../RELEASE.md) and
[CONTRIBUTING.md](../CONTRIBUTING.md).
