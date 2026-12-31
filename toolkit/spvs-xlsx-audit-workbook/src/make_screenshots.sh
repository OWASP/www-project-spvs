#!/usr/bin/env bash
#
# Regenerate screenshots/ from the demo workbooks.
#
# Run from the tool root (not from inside src/):
#
#     src/make_screenshots.sh
#
# The images in the README are renders of the workbook, so they go stale
# whenever the generator changes. CI cannot check that -- rendering needs
# LibreOffice, which is not a dependency of this tool and not on the runner
# -- so re-run this whenever generate_workbook.py changes anything visible,
# and commit the result alongside the workbooks.
#
# How it works: the workbook already defines its own print layout, and the
# screenshots are just pages of it, so nothing here positions a viewport by
# hand. LibreOffice exports a PDF and each screenshot is one page, trimmed.
#
# Page order is Instructions, then Controls, then Dashboard. Controls is
# fit_to_pages(2, 0) -- two pages wide, as many tall as it needs -- and
# LibreOffice paginates down before across, so the whole left half comes
# first and the right half (crosswalks and audit columns, the "scrolled
# right" view) starts exactly halfway through the Controls pages.
#
# Screenshots come from --demo workbooks: the shipped ones have blank audit
# columns, so their Dashboard would be all zeros and the charts empty. The
# demo files are gitignored; only the PNGs are committed.

set -euo pipefail

cd "$(dirname "$0")/.."

for tool in soffice pdftoppm magick pdfinfo; do
  command -v "$tool" >/dev/null || {
    echo "error: $tool is not installed; cannot render screenshots" >&2
    exit 1
  }
done

DPI=150
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

# LibreOffice does not recalculate an .xlsx on load by default, and
# XlsxWriter can only write a cached 0 for every formula (it has no formula
# engine). Without this the Dashboard renders as all zeros with empty
# charts -- which is exactly what the demo workbook exists to avoid.
mkdir -p "$work/lo/user"
cat > "$work/lo/user/registrymodifications.xcu" <<'XCU'
<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>
</oor:items>
XCU

for theme in light dark; do
  # "-dark" suffix on the dark set; the light set keeps the original names
  # so the README's existing links and anyone's bookmarks still resolve.
  suffix=""
  [ "$theme" = "dark" ] && suffix="-dark"

  book="SPVS_2.0_Audit_Workbook_${theme^}_demo.xlsx"
  echo "==> $theme"
  python3 src/generate_workbook.py --demo --theme "$theme" >/dev/null

  # -env:UserInstallation keeps this from colliding with a desktop
  # LibreOffice that is already running, which otherwise makes the
  # headless convert exit 0 having written nothing.
  soffice --headless -env:UserInstallation="file://$work/lo" \
    --convert-to pdf --outdir "$work" "$book" >/dev/null

  pdf="$work/${book%.xlsx}.pdf"
  [ -f "$pdf" ] || { echo "error: LibreOffice wrote no PDF for $theme" >&2; exit 1; }

  total=$(pdfinfo "$pdf" | awk '/^Pages:/ {print $2}')
  controls_pages=$((total - 2))  # minus Instructions and Dashboard
  if [ "$controls_pages" -le 0 ] || [ $((controls_pages % 2)) -ne 0 ]; then
    echo "error: expected an even number of Controls pages, got $controls_pages" >&2
    echo "       (is the Controls sheet still fit_to_pages(2, 0)?)" >&2
    exit 1
  fi
  left_page=2                                   # first page of the left half
  right_page=$((2 + controls_pages / 2))        # first page of the right half
  dash_page=$total

  render() {  # page -> trimmed png at $2
    pdftoppm -png -r "$DPI" -f "$1" -l "$1" "$pdf" "$work/one"
    magick "$work/one-$(printf '%02d' "$1").png" -trim +repage "$2"
  }

  render "$dash_page" "screenshots/dashboard${suffix}.png"
  # Height-capped so the Controls shots show the first screenful of rows
  # rather than a full printed page of them.
  render "$left_page" "$work/left.png"
  render "$right_page" "$work/right.png"
  magick "$work/left.png" -crop x584+0+0 +repage "screenshots/controls${suffix}.png"
  magick "$work/right.png" -crop x584+0+0 +repage "screenshots/audit${suffix}.png"

  rm -f "$book"
done

echo "==> wrote:"
ls -1 screenshots/*.png
