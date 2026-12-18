# SPVS 1.0 is locked

This folder holds the published **SPVS 1.0** standard, the project's first official
release (October 2025). It is frozen: the requirement text, levels, structure and
identifiers in this folder are stable and will not change. Adopters, auditors and
tooling can cite `v1.0-V#.#.#` identifiers against it with confidence that they will
not move.

Do not edit files in this folder. A CI guard
([`lock-released.yaml`](../.github/workflows/lock-released.yaml)) rejects pull requests
that modify it.

**1.0 is superseded by [2.0](../2.0/).** All 101 controls from this release were carried
into 2.0, most with new identifiers. To find where a 1.0 control now lives, use the
`source_version` and `source_req_id` columns in the
[2.0 requirements CSV](../2.0/OWASP_SPVS_2.0_-en_Requirements.csv).

Corrections and new controls target 2.0 — see [RELEASE.md](../RELEASE.md) and
[CONTRIBUTING.md](../CONTRIBUTING.md).
