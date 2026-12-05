# Community Tools

Tools built by the community to **check or apply** OWASP SPVS controls
against a real pipeline — self-assessment scripts, CI integrations,
dashboards, or conversational assessment aids.

## How this differs from `community-controls/`

[`community-controls/`](../community-controls/) is for proposing **new
controls** to eventually be added to a future SPVS release — it's a
staging CSV with a review/adoption lifecycle.

This folder is a different, parallel concept: tools that help a team check
their compliance with the controls that **already exist** in a released
SPVS version (currently [2.0](../2.0/)). A tool here doesn't change the
standard; it helps someone apply it.

## Catalog

| Tool | Author | Shape(s) | Stages Covered | Controls Covered | Link |
|---|---|---|---|---|---|
| spvs-level1-checker | [cameronww7](https://github.com/cameronww7) | CLI, GitHub Action, Claude Code skill | Plan, Develop, Integrate, Release, Operate | SPVS 2.0 Level 1 — 14/85 automated, 85/85 via guided review | [`cameronww7-spvs-level1-checker/`](cameronww7-spvs-level1-checker/) |
| spvs-audit-workbook | [cameronww7](https://github.com/cameronww7) | Excel workbook | Plan, Develop, Integrate, Release, Operate | SPVS 2.0 — all 291 controls, Levels 1-3 | [`cameronww7-spvs-audit-workbook/`](cameronww7-spvs-audit-workbook/) |
| spvs-control-explorer | [cameronww7](https://github.com/cameronww7) | Static HTML/JS (browser-based) | Plan, Develop, Integrate, Release, Operate | SPVS 2.0 — all 291 controls, Levels 1-3 | [`cameronww7-spvs-control-explorer/`](cameronww7-spvs-control-explorer/) |

## Adding your own tool

1. Create a folder named `<your-github-username>-<tool-name>/`.
2. Add a README explaining what it checks, which SPVS version/level it
   targets, and how to run it. You don't need to cover every control, or
   build more than one "shape" (a script alone is fine) — partial coverage
   is useful and expected.
3. Add a row to the catalog table above in the same PR.
4. If your tool reproduces control metadata (names, descriptions) from a
   release CSV, bundle a snapshot rather than requiring the SPVS repo to be
   checked out at runtime, and document how to refresh it if the source
   CSV changes.

PRs that add a new standard control (rather than a tool) belong in
[`community-controls/`](../community-controls/) instead — see its README
and the root [`CONTRIBUTING.md`](../CONTRIBUTING.md).

## Disclaimer

Everything in this folder is community-maintained and unofficial. These
tools are not endorsed or warranted by OWASP, and a passing check is
evidence toward meeting a control, not a certification of compliance.
