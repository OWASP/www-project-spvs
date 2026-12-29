# Images

Project banners and logos.

| File | Used by |
|---|---|
| `SPVS_Banner-2.0.png` | The header image in [README.md](../../README.md) |
| `SPVS_Banner.png` | The pre-2.0 banner, kept for reference |
| `SPVS_Logo.png` | Standalone logo, for slides and articles |
| `logo/spvs-192.png`, `logo/spvs-256.png`, `logo/spvs-512.png` | Hotlinked by `raw.githubusercontent.com` URL from [project.owasp.yaml](../../project.owasp.yaml) |

Do not rename or move the files under `logo/`. They are fetched by absolute URL from
outside the repository, so a rename breaks the project metadata rather than producing a
broken link you would notice here.

Reference images from repository documentation with a relative path. From the repository
root that is `![OWASP SPVS](assets/images/SPVS_Banner-2.0.png)`, and from a file inside
`docs/` it is `![OWASP SPVS](../assets/images/SPVS_Banner-2.0.png)`.
