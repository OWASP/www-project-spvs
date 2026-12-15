/**
 * Regenerate every screenshot in ../screenshots/.
 *
 * Why this exists
 * ----------------
 * The README shows a screenshot of each view. Until now those were shot
 * by hand with no committed process, so a layout change had no
 * reproducible way to reshoot them. This script drives a real build of
 * the app with Playwright and a synthetic, deterministically-seeded
 * audit workbook, so a reshoot after a visual change reproduces the same
 * picture rather than a new random one.
 *
 * Requires `npm run build` to have already produced ../spvs-visualizer.html,
 * and (once) `npx playwright install chromium`.
 *
 * Sections below: build a fake workbook -> launch the browser -> shoot
 * the home view with nothing loaded -> upload the workbook -> shoot
 * every other view.
 */

import { chromium } from "@playwright/test";
import { readFileSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const APP_HTML = resolve(HERE, "../../spvs-visualizer.html");
const CSV = resolve(HERE, "../data/OWASP_SPVS_2.0_-en_Requirements.csv");
const SCREENSHOTS = resolve(HERE, "../../screenshots");

const VIEWPORT = { width: 1600, height: 1040 };
const DEVICE_SCALE_FACTOR = 2;

/** View id -> screenshot filename. Order matches the nav, top to bottom. */
const VIEW_FILES = {
  sunburst: "zoomable-sunburst.png",
  subway: "subway-map.png",
  table: "periodic-table.png",
  heatmap: "density-heatmap.png",
  lookup: "framework-lookup.png",
  radar: "gap-radar.png",
  matrix: "matrix.png",
  diff: "scope-diff.png",
  history: "version-history.png",
  replay: "attack-replay.png",
};

/** The workbook's own status dropdown, cycled deterministically so every
 *  status (including blank) appears somewhere across the 291 controls. */
const FAKE_STATUSES = [
  "Implemented",
  "N/A - Compensating Control",
  "In Progress",
  "Not Started",
  "Not Applicable",
  "",
];

// ---------- fake workbook ----------

/** One field of a CSV row, handling a double-quoted, comma-containing cell. */
function splitCsvLine(line) {
  const out = [];
  let cell = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQuotes) {
      if (ch === '"' && line[i + 1] === '"') {
        cell += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        cell += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      out.push(cell);
      cell = "";
    } else {
      cell += ch;
    }
  }
  out.push(cell);
  return out;
}

/** Every req_id in the bundled standard, in file order. */
function readReqIds() {
  const text = readFileSync(CSV, "utf8").replace(/^﻿/, "");
  const lines = text.split(/\r\n|\r|\n/).filter((l) => l.length > 0);
  const headers = splitCsvLine(lines[0]).map((h) => h.trim());
  const reqIdCol = headers.indexOf("req_id");
  if (reqIdCol === -1) throw new Error("req_id column not found in the standard CSV");
  return lines.slice(1).map((line) => splitCsvLine(line)[reqIdCol]);
}

const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[i] = c >>> 0;
  }
  return t;
})();

function crc32(bytes) {
  let c = 0xffffffff;
  for (const b of bytes) c = CRC_TABLE[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

/** A minimal STORED-method zip, just enough to be a readable .xlsx --
 *  same approach as tests/helpers/build-workbook.ts, kept separate since
 *  a test helper shouldn't become a dependency of a committed script. */
function zip(parts) {
  const chunks = [];
  const central = [];
  let offset = 0;

  for (const part of parts) {
    const nameBytes = Buffer.from(part.name, "utf8");
    const crc = crc32(part.bytes);
    const size = part.bytes.length;

    const local = Buffer.alloc(30 + nameBytes.length);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(0, 6);
    local.writeUInt16LE(0, 8);
    local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(size, 18);
    local.writeUInt32LE(size, 22);
    local.writeUInt16LE(nameBytes.length, 26);
    nameBytes.copy(local, 30);
    chunks.push(local, Buffer.from(part.bytes));

    const cd = Buffer.alloc(46 + nameBytes.length);
    cd.writeUInt32LE(0x02014b50, 0);
    cd.writeUInt16LE(20, 4);
    cd.writeUInt16LE(20, 6);
    cd.writeUInt32LE(crc, 16);
    cd.writeUInt32LE(size, 20);
    cd.writeUInt32LE(size, 24);
    cd.writeUInt16LE(nameBytes.length, 28);
    cd.writeUInt32LE(offset, 42);
    nameBytes.copy(cd, 46);
    central.push(cd);

    offset += local.length + size;
  }

  const cdOffset = offset;
  const cdSize = central.reduce((n, c) => n + c.length, 0);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(parts.length, 8);
  eocd.writeUInt16LE(parts.length, 10);
  eocd.writeUInt32LE(cdSize, 12);
  eocd.writeUInt32LE(cdOffset, 16);

  return Buffer.concat([...chunks, ...central, eocd]);
}

const xmlEscape = (s) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function colRef(i) {
  let s = "";
  let n = i + 1;
  while (n > 0) {
    const r = (n - 1) % 26;
    s = String.fromCharCode(65 + r) + s;
    n = Math.floor((n - r) / 26);
  }
  return s;
}

/** Build a one-sheet "Controls" workbook with just Req ID and Status --
 *  the only two columns importWorkbook() requires. */
function buildFakeWorkbook(reqIds) {
  const enc = (s) => Buffer.from(s, "utf8");
  const cell = (ref, text) =>
    text === "" ? "" : `<c r="${ref}" t="inlineStr"><is><t>${xmlEscape(text)}</t></is></c>`;

  const rows = [`<row r="1">${cell("A1", "Req ID")}${cell("B1", "Status")}</row>`];
  reqIds.forEach((reqId, i) => {
    const r = i + 2;
    const status = FAKE_STATUSES[i % FAKE_STATUSES.length];
    rows.push(`<row r="${r}">${cell(`A${r}`, reqId)}${cell(`B${r}`, status)}</row>`);
  });

  return zip([
    {
      name: "xl/workbook.xml",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">` +
          `<sheets><sheet name="Controls" sheetId="1" r:id="rId1"/></sheets></workbook>`,
      ),
    },
    {
      name: "xl/_rels/workbook.xml.rels",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">` +
          `<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`,
      ),
    },
    {
      name: "xl/worksheets/sheet1.xml",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">` +
          `<sheetData>${rows.join("")}</sheetData></worksheet>`,
      ),
    },
  ]);
}

// ---------- shoot ----------

async function main() {
  if (!existsSync(APP_HTML)) {
    throw new Error(`${APP_HTML} does not exist -- run "npm run build" first`);
  }

  const workbook = buildFakeWorkbook(readReqIds());

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: VIEWPORT, deviceScaleFactor: DEVICE_SCALE_FACTOR });

  await page.goto(`file://${APP_HTML}`);
  await page.waitForSelector(".nav-link");

  await page.screenshot({ path: resolve(SCREENSHOTS, "control-web.png") });
  console.log("control-web.png (nothing loaded)");

  await page.setInputFiles("#workbook-upload", {
    name: "fake-assessment.xlsx",
    mimeType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    buffer: workbook,
  });
  await page.waitForSelector(".badge:not(.badge-quiet)");

  for (const [id, file] of Object.entries(VIEW_FILES)) {
    await page.click(`a.nav-link[href="#/${id}"]`);
    await page.waitForSelector(`a.nav-link[href="#/${id}"][aria-current="page"]`);
    await page.waitForTimeout(200); // let the view's chart finish laying out
    await page.screenshot({ path: resolve(SCREENSHOTS, file) });
    console.log(`${file} (assessment loaded)`);
  }

  await browser.close();
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
