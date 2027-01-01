#!/usr/bin/env bash
#
# Regenerate screenshots/ from the sample workbooks: every visible sheet, in
# both themes.
#
# Run from the tool root (not from inside src/):
#
#     src/make_screenshots.sh
#
# The images in the README are renders of the workbook, so they go stale
# whenever the generator changes anything visible. CI cannot check that --
# rendering needs LibreOffice, which is not a dependency of this tool -- so
# re-run this after any visible change and commit the result.
#
# How it works: each sheet already defines its own print area, so a sheet's
# screenshot is simply the first page of that sheet in a PDF export. Pages
# are matched to sheets by their text, scanning forward, never by a fixed
# page number: Gaps, Controls, Legend and Resources each run to several
# pages, and those counts move as the standard grows.
#
# Screenshots come from --demo workbooks, which carry fabricated audit data
# so the charts and counts have real numbers in them. Those files are
# gitignored; only the PNGs are committed.
#
# No recalculation workaround is needed: generate_workbook.py writes each
# formula together with the value it evaluates to, so LibreOffice renders
# real numbers without being told to recalculate on load.

set -euo pipefail

cd "$(dirname "$0")/.."

for tool in soffice pdftoppm pdftotext pdfinfo magick; do
  command -v "$tool" >/dev/null || {
    echo "error: $tool is not installed; cannot render screenshots" >&2
    exit 1
  }
done

DPI=150
MAX_HEIGHT=1100   # long table sheets get cropped to roughly a screenful

# sheet-order list of "output-name<TAB>text that identifies the sheet's first
# page". Order matters: the scan moves forward only, so a marker that also
# appears on a later sheet cannot match the wrong one.
SHEETS=$(cat <<'LIST'
start-here	SPVS 2.0 Audit Workbook
maturity-map	SPVS 2.0 Maturity Map
dashboard	SPVS 2.0 Dashboard
control-lookup	SPVS 2.0 Control Lookup
gaps	SPVS 2.0 Gaps
controls	Req ID
audit-info	SPVS 2.0 Audit Info
legend	SPVS 2.0 Legend
resources	SPVS 2.0 Resources
LIST
)

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

# One run writes the sample copy for every theme.
echo "==> building sample workbooks"
python3 src/generate_workbook.py --demo >/dev/null

for theme in light dark; do
  # The dark set gets a "-dark" suffix; the light set keeps the plain names
  # the README already links.
  suffix=""
  [ "$theme" = "dark" ] && suffix="-dark"

  book="SPVS_2.0_Audit_Workbook_Sample_${theme^}.xlsx"
  echo "==> $theme"
  [ -f "$book" ] || { echo "error: $book was not built" >&2; exit 1; }

  # -env:UserInstallation keeps this from colliding with a desktop
  # LibreOffice that is already running, which otherwise makes the headless
  # convert exit 0 having written nothing.
  soffice --headless -env:UserInstallation="file://$work/lo" \
    --convert-to pdf --outdir "$work" "$book" >/dev/null

  pdf="$work/${book%.xlsx}.pdf"
  [ -f "$pdf" ] || { echo "error: LibreOffice wrote no PDF for $theme" >&2; exit 1; }
  pages=$(pdfinfo "$pdf" | awk '/^Pages:/ {print $2}')

  from=1
  while IFS=$'\t' read -r name marker; do
    [ -z "$name" ] && continue
    found=""
    for ((p = from; p <= pages; p++)); do
      # Collapse whitespace first. pdftotext breaks lines on layout, not on
      # meaning, so a two-word marker like "Req ID" can arrive as "Req\nID"
      # and a literal match would skip the page -- landing on a later one
      # that happens to contain the words, which is a silently wrong
      # screenshot rather than an error.
      if pdftotext -f "$p" -l "$p" "$pdf" - 2>/dev/null \
         | tr '\n' ' ' | tr -s ' ' | grep -qF "$marker"; then
        found="$p"
        break
      fi
    done
    if [ -z "$found" ]; then
      # Loudly, rather than cropping whichever page happened to be next: a
      # silently wrong screenshot is worse than no screenshot.
      echo "error: no page found for '$name' (looking for \"$marker\") in the $theme build" >&2
      exit 1
    fi
    pdftoppm -png -r "$DPI" -f "$found" -l "$found" "$pdf" "$work/page"
    src=$(ls "$work"/page-*.png | head -1)
    # -strip drops render metadata; -colors 256 is what makes these
    # affordable to commit. These are flat-colour UI renders, so quantising
    # costs about 0.25% RMSE and two thirds of the file size. Eighteen
    # full-colour PNGs would be ~5 MB in a repository that keeps binaries
    # forever.
    magick "$src" -trim +repage -crop "x${MAX_HEIGHT}+0+0" +repage \
      -strip -colors 256 "screenshots/${name}${suffix}.png"
    rm -f "$work"/page-*.png
    printf '    %-16s page %s\n' "$name" "$found"
    from=$((found + 1))
  done <<< "$SHEETS"

  rm -f "$book"
done

echo "==> wrote:"
ls -1 screenshots/*.png
