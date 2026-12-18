# SPVS Release Policy

How SPVS versions are numbered, what changes between them, which folders are frozen, and
how to cite a control so the reference survives the next release.

## Release types

SPVS ships two kinds of release. Knowing which one you are reading tells you how much to
trust the numbering and how to get involved.

### Official releases

**1.0 and 2.0 are official releases.** These are the consolidated standard: the full
control set across all five stages, reviewed, numbered, and stable enough to build a
program against. When you adopt SPVS or cite it in an assessment, you cite an official
release.

### Community feedback releases

**1.5 (AI Pipeline Security) and 1.6 (Supply Chain Attack Response) are community
feedback releases.** These are focused control sets published between official releases,
each responding to a specific shift in the threat landscape. They ship early and in the
open, deliberately:

- **They are demand-driven.** Each is built from real incidents and ecosystem changes.
  Every control in 1.6 carries an incident anchor.
- **They are drafts by design.** Wording, scope and levels are open to challenge.
  Community review happens *before* the controls join the standard, not after.
- **They roll up.** Controls that survive review are consolidated into the next official
  release. Of the 291 controls in 2.0, 127 came from 1.5 and 50 from 1.6.

If a control seems wrong, too heavy, untestable or missing, that reaction is exactly the
input these releases exist to collect.

## Repository layout

```text
/
├── 1.0/    official release        (locked)
├── 1.5/    community feedback: AI  (locked)
├── 1.6/    community feedback: supply chain (locked)
├── 2.0/    official release        (current — corrections accepted)
└── community-controls/             staging for proposed new controls
```

New adopters should start at **2.0**. It supersedes 1.0, 1.5 and 1.6.

## What is locked

`1.0/`, `1.5/` and `1.6/` are frozen. Requirement text, levels, structure and identifiers
in those folders will not change, so downstream adopters, auditors and tooling can cite
against them with confidence. Each carries a `LOCKED.md` saying so, and
[`.github/workflows/lock-released.yaml`](.github/workflows/lock-released.yaml) rejects
pull requests that modify them.

`2.0/` is the current edition and remains writable. Corrections to a released 2.0 control
follow [Editing an Existing Control](CONTRIBUTING.md#editing-an-existing-control) —
including the numbering rules and change tags, which exist so that identifiers are never
silently reused.

## Proposing changes

- **A new control** goes to [`community-controls/`](community-controls/README.md), never
  directly into a release requirements file. See
  [CONTRIBUTING.md](CONTRIBUTING.md#proposing-a-new-control).
- **A correction to an existing 2.0 control** edits the 2.0 requirements CSV directly.
- **A correction to a locked release** is not accepted. Raise it against 2.0 instead.

When maintainers prepare a release, they select accepted rows from the community controls
file, promote them into the release CSV, and record the assigned ID in the proposal's
`adopted_as` column so the lineage stays visible.

## Referencing across versions

Each control has an identifier in the form
`<category>.<sub-category>.<requirement>` — for example `V1.1.1`, where `V1` is the
stage, `V1.1` is the sub-category, and the final element is the requirement.

**Identifiers changed between 1.x and 2.0.** Consolidating three releases meant
renumbering sub-categories, so the same control may have a different ID in different
versions. Identity and Access Management, for instance, was `V1.1` in 1.x and is `V1.3`
in 2.0.

For that reason, cite controls with a version prefix:

```
v2.0-V1.1.1
```

Read as: requirement 1, in sub-category V1.1 (Security Requirements and Risk Assessment),
of the Plan stage, as defined in SPVS 2.0. The `v` is always lowercase.

An identifier written without the version prefix should be taken to mean the current
release. Reports, tools and anything else that needs to stay stable over time should
always include the prefix.

To migrate an existing program from an earlier release, use the `source_version` and
`source_req_id` columns in the
[2.0 requirements CSV](2.0/OWASP_SPVS_2.0_-en_Requirements.csv). Every control records
which release it came from and what its ID was there. Controls new in 2.0 carry source
version `2.0`.

## Cadence

SPVS does not release on a fixed schedule. Official releases happen when there is enough
consolidated, reviewed change to justify one. Community feedback releases happen when the
threat landscape shifts enough that waiting would leave the standard materially behind —
which is why 1.5 and 1.6 appeared within months of each other.
