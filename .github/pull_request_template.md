<!--
Before opening:

- New controls go in community-controls/, never directly into a release requirements
  file (1.0/, 2.0/, ...). See CONTRIBUTING.md.
- 1.0/, 1.5/ and 1.6/ are locked. Corrections target 2.0/. See RELEASE.md.
- For a new or changed control, please open an issue first and link it below, so the
  discussion stays in one place.
-->

## Summary

<!-- What this changes and why, in two or three sentences. -->

Relates to #

## What changed

<!-- One line per meaningful change. -->

-

## Test plan

<!--
Tick what you actually did. Leave unticked anything you could not verify and say why —
an honest unchecked box is more useful to a reviewer than a checked one you guessed at.
Delete rows that do not apply.
-->

- [ ] Control rows parse with the correct column count, and the CSV loads cleanly
- [ ] Control IDs follow the numbering rules in CONTRIBUTING.md, with no reused identifiers
- [ ] New rows sit under the correct section marker, markers themselves unedited
- [ ] Mappings checked against source (NIST 800-53, NIST SSDF, OWASP CI/CD Top 10)
- [ ] Any counts or figures quoted in prose were regenerated from the requirements CSV
- [ ] Links resolve; relative links used in repo docs, absolute links in `index.md` / `info.md`
- [ ] No changes to locked release folders (`1.0/`, `1.5/`, `1.6/`)

## Anything a reviewer should look at closely

<!-- Judgement calls, things you were unsure about, or areas you would like challenged. -->
