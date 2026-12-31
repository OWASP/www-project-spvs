/**
 * Low-level ZIP reader hardening.
 *
 * A central directory entry's name/extra/comment lengths are read straight
 * off attacker-controlled bytes. Before reading the name itself, those
 * lengths must be checked against the buffer, or a crafted/truncated
 * archive throws a bare RangeError instead of ZipError -- which skips the
 * caller's "not a readable .xlsx" handling.
 */

import { describe, expect, it } from "vitest";
import { ZipArchive, ZipError } from "../app/data/zip";

/** A central directory + EOCD, no local entries, whose one record claims a
 *  name far longer than the buffer has room for. */
function craftOverrunCentralDirectory(): ArrayBuffer {
  const nameLen = 999;
  const cd = new Uint8Array(46);
  const cv = new DataView(cd.buffer);
  cv.setUint32(0, 0x02014b50, true); // central directory signature
  cv.setUint16(28, nameLen, true); // name length (claimed, not actually present)

  const eocd = new Uint8Array(22);
  const ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true); // end-of-central-directory signature
  ev.setUint16(8, 1, true); // entries on this disk
  ev.setUint16(10, 1, true); // entries total
  ev.setUint32(12, cd.length, true); // central directory size
  ev.setUint32(16, 0, true); // central directory offset

  const out = new Uint8Array(cd.length + eocd.length);
  out.set(cd, 0);
  out.set(eocd, cd.length);
  return out.buffer;
}

describe("ZipArchive.open", () => {
  it("rejects a central directory entry whose declared name length runs past the buffer", () => {
    expect(() => ZipArchive.open(craftOverrunCentralDirectory())).toThrow(ZipError);
  });
});
