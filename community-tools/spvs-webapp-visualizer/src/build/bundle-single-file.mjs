/**
 * Post-build step: fold dist/ into one self-contained HTML file.
 *
 * Why this exists
 * ---------------
 * The tool has to open by double-clicking, like every other tool in
 * community-tools/. A normal Vite build cannot do that: it emits
 * `<script type="module">`, and ES modules are subject to CORS even for a
 * file sitting in the same directory. Under `file://` the page's origin
 * is `null`, so Chrome refuses its own bundle with:
 *
 *   Access to script at 'file:///.../index.js' from origin 'null' has
 *   been blocked by CORS policy
 *
 * A classic (non-module) inline script has no such restriction. So the
 * app is built as a single IIFE chunk and inlined here, together with the
 * stylesheet.
 *
 * The trade-off, stated plainly in the README: no code-splitting, so
 * every view ships in one file. For a local file with no network that is
 * faster than 20 round trips, but it does mean the bundle grows with the
 * view count and has to stay watched.
 *
 * CSP stays strict. The inline script is pinned by sha256 hash rather
 * than opened up with 'unsafe-inline', so only *this* script may run.
 */

import { createHash } from "node:crypto";
import { readFileSync, readdirSync, writeFileSync, rmSync } from "node:fs";
import { join } from "node:path";

const DIST = "dist";
// One level up: the finished page is the tool's entry point and
// belongs at the folder root, beside the README.
const OUT = "../spvs-visualizer.html";

const files = readdirSync(join(DIST, "assets"));
const jsFiles = files.filter((f) => f.endsWith(".js"));
if (jsFiles.length !== 1) {
  throw new Error(
    `expected exactly one JS chunk, found ${jsFiles.length}: ${jsFiles.join(", ")}. ` +
      "Code-splitting breaks the single-file build; check inlineDynamicImports.",
  );
}
const js = readFileSync(join(DIST, "assets", jsFiles[0]), "utf8");
// Vite inlines the stylesheet into the IIFE (it injects a <style> at
// runtime), so a separate .css file is normal to be absent.
const cssName = files.find((f) => f.endsWith(".css"));
const css = cssName ? readFileSync(join(DIST, "assets", cssName), "utf8") : "";
let html = readFileSync(join(DIST, "index.html"), "utf8");

// Fail rather than silently emitting a page that cannot run from disk.
// Vite always writes type="module" on the entry tag regardless of chunk
// format, so the tag proves nothing -- check the chunk itself for ESM
// syntax, which is what the browser would actually reject over file://.
if (/^\s*(import|export)[\s{*]/m.test(js)) {
  throw new Error(
    "JS chunk contains ESM syntax; it would be blocked by CORS from file://. " +
      "Set build.rollupOptions.output.format to 'iife'.",
  );
}

// The hash must cover the EXACT text node the browser sees between the
// script tags -- including any surrounding whitespace. Build that string
// once and use it for both the hash and the inlining, so the two can
// never drift.
const scriptBody = js;
const scriptHash = createHash("sha256").update(scriptBody, "utf8").digest("base64");

// Drop the built tags, then inline. Attribute order is Vite's, so match
// loosely rather than pinning an exact string.
html = html
  .replace(/<script[^>]*src="[^"]*"[^>]*><\/script>/g, "")
  .replace(/<link[^>]*rel="stylesheet"[^>]*>/g, "");

const csp = [
  "default-src 'none'",
  `script-src 'sha256-${scriptHash}'`,
  // Svelte injects component styles as inline <style> at runtime, which
  // cannot be hashed ahead of time.
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data:",
  "font-src 'self'",
  // No network destination at all: the CSV is compiled into the bundle.
  "connect-src 'none'",
  "form-action 'none'",
  "base-uri 'none'",
].join("; ");

html = html.replace(
  /<meta\s+http-equiv="Content-Security-Policy"[\s\S]*?\/?>/,
  `<meta http-equiv="Content-Security-Policy" content="${csp}" />`,
);

// Replacer FUNCTIONS, not replacement strings. In a replacement string
// `$&`, `$\'` and `` $` `` are substitution patterns, and minified JS is
// full of those sequences -- using a string here silently corrupts the
// bundle, and the only symptom is a CSP hash mismatch at runtime.
if (css) html = html.replace("</head>", () => `<style>${css}</style>\n</head>`);
html = html.replace("</body>", () => `<script>${scriptBody}</script>\n</body>`);

// Prove the inlined body is byte-for-byte what we hashed, so a future
// edit to this script cannot reintroduce that class of corruption.
const inlined = html.match(/<script>([\s\S]*)<\/script>/)?.[1];
if (inlined !== scriptBody) {
  throw new Error("inlined script does not match the hashed body; the CSP hash would not validate");
}

// This file is committed into a Jekyll site. Jekyll renders .html through
// Liquid, which treats {{ and {% as template syntax -- a minifier that
// emitted either would break the build of the whole OWASP project
// website, not just this tool. Today's output contains neither; this
// makes sure a future one cannot change that silently.
for (const token of ["{{", "{%"]) {
  if (html.includes(token)) {
    throw new Error(
      `output contains "${token}", which Jekyll would interpret as Liquid template syntax ` +
        "and fail the site build. Adjust the build so it is not emitted.",
    );
  }
}

writeFileSync(OUT, html, "utf8");

// dist/ was scaffolding for this file; leaving it would commit the same
// app twice, in a form that cannot be opened.
rmSync(DIST, { recursive: true, force: true });

const kb = (n) => `${(n / 1024).toFixed(0)} kB`;
console.log(`Wrote ${OUT}  (${kb(html.length)} total: ${kb(js.length)} js, ${kb(css.length)} css)`);
console.log(`CSP script-src pinned to sha256-${scriptHash.slice(0, 16)}...`);
