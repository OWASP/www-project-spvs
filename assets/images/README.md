# Images

Project banners and logos.

| File | Used by |
|---|---|
| `SPVS_Banner-2.0.png` | The header image in [README.md](../../README.md) |
| `spvs-2-0-release.png` | The 2.0 release card in [README.md](../../README.md#spvs-20-current-release) |
| `spvs-controls-by-stage.png` | The stage and level chart in [README.md](../../README.md#requirement-categories) |
| `spvs-hero.png` | The closing image in [README.md](../../README.md); a squarer crop of the banner artwork, also suited to slides and social cards |
| `SPVS_Banner.png` | The pre-2.0 banner, kept for reference |
| `SPVS_Logo.png` | Standalone logo, for slides and articles |
| `logo/spvs-192.png`, `logo/spvs-256.png`, `logo/spvs-512.png` | Hotlinked by `raw.githubusercontent.com` URL from [project.owasp.yaml](../../project.owasp.yaml) |

`spvs-2-0-release.png` and `spvs-controls-by-stage.png` have release-specific numbers
baked into them. They need regenerating, not just relabelling, when the control counts
change.

Do not rename or move the files under `logo/`. They are fetched by absolute URL from
outside the repository, so a rename breaks the project metadata rather than producing a
broken link you would notice here.

Reference images from repository documentation with a relative path. From the repository
root that is `![OWASP SPVS](assets/images/SPVS_Banner-2.0.png)`, and from a file inside
`docs/` it is `![OWASP SPVS](../assets/images/SPVS_Banner-2.0.png)`.
