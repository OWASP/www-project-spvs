# SPVS Toolkit

Reference tools, built and maintained by the OWASP SPVS project, that show
how the controls in a released SPVS version can actually be checked,
tracked, and audited against a real pipeline.

They exist to make the standard concrete. A control that reads "Verify
that branch protection rules are enforced on all repositories" is easier
to act on once you have seen a script resolve it against a live repo, and
easier to argue about once you can see where automation stops and human
judgement has to start.

**Take these and run.** Fork them, strip them down, wire them into your
own tooling, or read them once and build something better. That is what
they are for.

## This folder is not open for tool submissions

We don't accept third-party tools into this folder, and we'd rather say so
plainly than let someone spend a weekend on a PR we're going to decline.

The reason is maintenance, not quality. These tools encode the control set
of a specific SPVS version. When the standard changes, every tool here has
to change with it — the bundled control data regenerates, coverage
tables move, checks get added. That only works if the same people who
maintain the standard maintain the tools. A directory of third-party
submissions would be stale within a release or two, and stale compliance
tooling is worse than none: it tells people they are covered when they
are not.

**So where should your work go?**

- **Built something of your own?** Keep it in your own repository, where
  you control its release cycle. Link it from a blog post, a conference
  talk, the OWASP Slack — we're glad it exists, it just isn't maintained
  here.
- **Found a bug, or a control one of these tools gets wrong?** Open an
  issue. That's the most useful thing you can send us.
- **Found a security vulnerability in one of these tools?** Report it
  privately as described in [`SECURITY.md`](../SECURITY.md) instead of
  opening a public issue.
- **Think a tool should check something it doesn't?** Open an issue
  describing the control and how you'd verify it. If it's automatable,
  we want it.
- **Want to propose a new control for the standard itself?** That's a
  different process entirely — see
  [`community-controls/`](../community-controls/).

Pull requests that fix a bug, correct a control mapping, or improve the
docs in an existing tool are welcome.

## How this differs from `community-controls/`

[`community-controls/`](../community-controls/) is for proposing **new
controls** to eventually be added to a future SPVS release — it's a
staging CSV with a review and adoption lifecycle. See the root
[`CONTRIBUTING.md`](../CONTRIBUTING.md) if that's what you're here for.

This folder is a different, parallel concept: tools that help a team check
their compliance with the controls that **already exist** in a released
SPVS version (currently [2.0](../2.0/)). A tool here doesn't change the
standard; it helps someone apply it.

## The tools

Each tool is a self-contained folder with its own README, so you can copy
one out and have it keep working.

They are built to compose rather than compete. The CLI checks what a machine
can check and writes a report; the GitHub Action runs that same CLI on every
push; the skill interviews you through the controls no API can reach and
merges the CLI's findings into one answer; the explorer imports that report
to browse and finish by hand; and the visualizer reads a filled-in audit
workbook and draws where you actually stand. Pick the one that matches how
your team works — you are not meant to run all six.

## Available now

### `spvs-xlsx-audit-workbook`

**A spreadsheet.** All 291 controls, every field from the requirements CSV,
nine tabs, in light and dark.

| | |
|---|---|
| ![The Dashboard tab, light](spvs-xlsx-audit-workbook/screenshots/dashboard.png) | ![The Dashboard tab, dark](spvs-xlsx-audit-workbook/screenshots/dashboard-dark.png) |
| ![The Control Lookup tab, light](spvs-xlsx-audit-workbook/screenshots/control-lookup.png) | ![The Control Lookup tab, dark](spvs-xlsx-audit-workbook/screenshots/control-lookup-dark.png) |

Open it, set a Status, and every other tab recalculates around you: where
you stand per stage, how far off the next maturity level you are, which
controls are still open or still missing proof, and whether the ones you
have claimed can actually be evidenced.

**Use it if** you are running an audit that takes weeks and gets revisited,
you want the NIST and OWASP CI/CD crosswalks in the same row as the control,
or you would simply rather be handed a file than install something.

[Read more →](spvs-xlsx-audit-workbook/README.md)

## In development

**These are not in this folder yet.** Each lands in its own pull request,
and gets its own section above — with screenshots and a link — once it does.

| Tool | Shape | What it will do |
|---|---|---|
| `spvs-webapp-control-explorer` | Browser app | All 291 controls in one offline HTML file: search, filter, tag and self-audit, with the crosswalks alongside. Imports the CLI's report, so the automated answers arrive already filled in |
| `spvs-webapp-visualizer` | Browser app | Eleven views over the standard, from the shape of the control set to the gaps in your own pipeline. Drop in a filled-in audit workbook and it recolours from "what SPVS is" to "where we are" |
| `spvs-skill-level1-self-assessment` | Claude Code skill | The conversational half: walks you through the Level 1 controls no API can verify — policy, ownership, process — and merges the CLI's results into a single report |
| `spvs-cli-level1-checker` | Command line | The automated half: resolves 26 of the 85 Level 1 controls against a live GitHub repository and writes the report the other tools read |
| `spvs-github-action-level1-checker` | GitHub Action | The same checker on every push, reporting rather than failing the build, so drift shows up as it happens instead of at the next audit |

## Building on these

[`DEVELOPMENT.md`](DEVELOPMENT.md) documents the conventions these follow
— dependency policy, Python and JavaScript style, file layout, and the
security checklist every tool here is held to. It's written for whoever
maintains these next, but it's also the fastest way to understand why a
tool is built the way it is before you fork it.

## License

Two licenses apply here, matching the [OWASP projects
policy](https://policy.owasp.org/operational/projects.html): source code
takes an OSI-approved license, documentation takes a Creative Commons one.

- **Code** — every script, stylesheet, HTML entry point and generator in
  this folder is under [Apache-2.0](LICENSE).
- **Documentation and control data** — this README, `DEVELOPMENT.md`, each
  tool's own README, and any snapshot regenerated from the SPVS
  requirements CSV stay under [CC BY-SA 4.0](../LICENSE.md), the same
  license as the standard.

Fork a tool into a commercial pipeline on Apache-2.0 terms; the control
text it carries is still the standard's, under CC BY-SA 4.0.

## Disclaimer

These tools are reference implementations maintained by the SPVS project.
They are **not** an OWASP-endorsed certification, audit, or compliance
attestation. Output from any of them is evidence toward a
self-assessment, not a guarantee of compliance, and no result here should
be represented as an OWASP finding.
