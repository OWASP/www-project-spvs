/**
 * A minimal, read-only ZIP reader. No dependencies.
 *
 * An .xlsx is a ZIP of XML parts, so reading one needs an inflate. Rather
 * than take a dependency for that, this walks the ZIP central directory
 * by hand and hands the compressed bytes to `DecompressionStream`, which
 * every target browser already has. (The obvious library, SheetJS `xlsx`,
 * is stuck on npm at 0.18.5 with two unfixed high-severity advisories --
 * prototype pollution and ReDoS -- so it would fail this project's own
 * dependency-audit gate.)
 *
 * It reads only what a spreadsheet needs: stored and deflated entries,
 * no encryption, no multi-disk archives, no ZIP64. Anything else is
 * reported rather than guessed at.
 *
 * Hostile input is assumed. An uploaded file is untrusted, so there are
 * caps on entry count and on total inflated bytes, which is what stops a
 * zip bomb from taking the tab down.
 */

/** Caps chosen well above a real workbook (291 rows, ~20 parts, ~1 MB inflated). */
const MAX_ENTRIES = 512;
const MAX_TOTAL_INFLATED = 64 * 1024 * 1024;
const MAX_ENTRY_INFLATED = 32 * 1024 * 1024;

const SIG_EOCD = 0x06054b50;
const SIG_CENTRAL = 0x02014b50;

export class ZipError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ZipError";
  }
}

interface Entry {
  name: string;
  /** 0 = stored, 8 = deflate. Anything else is rejected. */
  method: number;
  compressedSize: number;
  uncompressedSize: number;
  localHeaderOffset: number;
}

export class ZipArchive {
  private constructor(
    private readonly buf: ArrayBuffer,
    private readonly view: DataView,
    private readonly entries: Map<string, Entry>,
  ) {}

  /** Parse the central directory. Throws ZipError on anything unsupported. */
  static open(data: ArrayBuffer): ZipArchive {
    const view = new DataView(data);
    if (data.byteLength < 22) throw new ZipError("file is too small to be a zip archive");

    // The end-of-central-directory record sits at the end, after a
    // variable-length comment, so it has to be scanned for backwards.
    let eocd = -1;
    const scanFloor = Math.max(0, data.byteLength - 22 - 0xffff);
    for (let i = data.byteLength - 22; i >= scanFloor; i--) {
      if (view.getUint32(i, true) === SIG_EOCD) {
        eocd = i;
        break;
      }
    }
    if (eocd === -1) throw new ZipError("not a zip archive (no end-of-central-directory record)");

    const entryCount = view.getUint16(eocd + 10, true);
    if (entryCount === 0xffff) throw new ZipError("ZIP64 archives are not supported");
    if (entryCount > MAX_ENTRIES) throw new ZipError(`archive has ${entryCount} entries, limit is ${MAX_ENTRIES}`);

    const entries = new Map<string, Entry>();
    let p = view.getUint32(eocd + 16, true);

    for (let i = 0; i < entryCount; i++) {
      if (p + 46 > data.byteLength || view.getUint32(p, true) !== SIG_CENTRAL) {
        throw new ZipError(`corrupt central directory at entry ${i + 1}`);
      }
      const flags = view.getUint16(p + 8, true);
      // Bit 0 is the encryption flag. We cannot read an encrypted entry
      // and must not pretend the empty result is the file's contents.
      if (flags & 0x1) throw new ZipError("encrypted archives are not supported");

      const method = view.getUint16(p + 10, true);
      const compressedSize = view.getUint32(p + 20, true);
      const uncompressedSize = view.getUint32(p + 24, true);
      const nameLen = view.getUint16(p + 28, true);
      const extraLen = view.getUint16(p + 30, true);
      const commentLen = view.getUint16(p + 32, true);
      const localHeaderOffset = view.getUint32(p + 42, true);

      // A truncated or crafted archive can declare a name/extra/comment
      // length that runs past the buffer. Catch that here with a ZipError
      // rather than letting the Uint8Array constructor below throw a bare
      // RangeError, which would skip the caller's "not a readable .xlsx"
      // handling and surface a raw stack trace instead.
      if (p + 46 + nameLen + extraLen + commentLen > data.byteLength) {
        throw new ZipError(`corrupt central directory at entry ${i + 1}`);
      }

      const name = new TextDecoder("utf-8").decode(new Uint8Array(data, p + 46, nameLen));
      // Only ever read by exact, known name, but reject traversal anyway
      // so this stays safe if it is reused for anything that writes.
      if (!name.includes("..") && !name.startsWith("/")) {
        entries.set(name, { name, method, compressedSize, uncompressedSize, localHeaderOffset });
      }
      p += 46 + nameLen + extraLen + commentLen;
    }

    return new ZipArchive(data, view, entries);
  }

  has(name: string): boolean {
    return this.entries.has(name);
  }

  names(): string[] {
    return [...this.entries.keys()];
  }

  /** Inflate one entry to text. Throws if absent, too large, or oddly compressed. */
  async readText(name: string): Promise<string> {
    const entry = this.entries.get(name);
    if (!entry) throw new ZipError(`archive has no entry "${name}"`);
    if (entry.uncompressedSize > MAX_ENTRY_INFLATED) {
      throw new ZipError(`entry "${name}" declares ${entry.uncompressedSize} bytes, limit is ${MAX_ENTRY_INFLATED}`);
    }

    // The local header repeats the name/extra lengths, and they can
    // differ from the central directory's, so the data offset must be
    // computed from the local header.
    const lo = entry.localHeaderOffset;
    if (lo + 30 > this.buf.byteLength) throw new ZipError(`entry "${name}" has a bad local header offset`);
    const nameLen = this.view.getUint16(lo + 26, true);
    const extraLen = this.view.getUint16(lo + 28, true);
    const start = lo + 30 + nameLen + extraLen;
    if (start + entry.compressedSize > this.buf.byteLength) {
      throw new ZipError(`entry "${name}" extends past the end of the file`);
    }

    const raw = new Uint8Array(this.buf, start, entry.compressedSize);

    if (entry.method === 0) return new TextDecoder("utf-8").decode(raw);
    if (entry.method !== 8) throw new ZipError(`entry "${name}" uses unsupported compression method ${entry.method}`);

    // A ZIP member is a raw deflate stream (no zlib header).
    //
    // Fed from a ReadableStream built directly over the bytes rather than
    // via Blob.stream(): it is one less indirection, and Blob.stream() is
    // missing in jsdom, so this keeps the tests exercising the same code
    // path the browser runs.
    const source = new ReadableStream<BufferSource>({
      start(controller) {
        controller.enqueue(raw);
        controller.close();
      },
    });

    const reader = source.pipeThrough(new DecompressionStream("deflate-raw")).getReader();
    const chunks: Uint8Array[] = [];
    let total = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      // Checked while inflating, not after: a zip bomb must not be fully
      // expanded into memory before being rejected.
      if (total > MAX_ENTRY_INFLATED) {
        await reader.cancel();
        throw new ZipError(`entry "${name}" inflated past the ${MAX_ENTRY_INFLATED} byte limit`);
      }
      chunks.push(value);
    }

    const out = new Uint8Array(total);
    let at = 0;
    for (const chunk of chunks) {
      out.set(chunk, at);
      at += chunk.byteLength;
    }
    return new TextDecoder("utf-8").decode(out);
  }

  /** Total declared inflated size, for a zip-bomb check before reading. */
  declaredInflatedSize(): number {
    let total = 0;
    for (const e of this.entries.values()) total += e.uncompressedSize;
    return total;
  }

  /** Throw if the archive claims to inflate to more than we will handle. */
  assertSaneSize(): void {
    const total = this.declaredInflatedSize();
    if (total > MAX_TOTAL_INFLATED) {
      throw new ZipError(`archive declares ${total} inflated bytes, limit is ${MAX_TOTAL_INFLATED}`);
    }
  }
}
