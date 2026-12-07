// main.ts — news-image-dec07 entrypoint.
// Copies the pre-built broadsheet (entry.png, drawn by draw_poster.py in
// this repository) to $MAKEFUN_OUTPUT_DIR/entry.png and validates it first:
// PNG signature, 1024x1024 dimensions, size at most 1 MiB, and every PNG
// chunk's CRC. Deterministic: the same bytes are written on every run.
// Node 22, standard library only; no network.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_BYTES = 1048576;
const EXPECTED_W = 1024;
const EXPECTED_H = 1024;

const PNG_SIG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

// CRC-32 (IEEE) table, built once at load.
const CRC_TABLE: Uint32Array = (() => {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) {
      c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    }
    table[n] = c >>> 0;
  }
  return table;
})();

function crc32(buf: Buffer): number {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

function fail(message: string): never {
  throw new Error(`entry.png validation failed: ${message}`);
}

function validatePng(data: Buffer): void {
  if (data.length < 8 || !data.subarray(0, 8).equals(PNG_SIG)) {
    fail("missing PNG signature");
  }
  if (data.length > MAX_BYTES) {
    fail(`size ${data.length} exceeds ${MAX_BYTES} bytes`);
  }
  // Walk the chunks, checking each CRC, and read the IHDR dimensions.
  let offset = 8;
  let sawIhdr = false;
  let sawIend = false;
  while (offset + 8 <= data.length) {
    const length = data.readUInt32BE(offset);
    const type = data.subarray(offset + 4, offset + 8).toString("ascii");
    const chunkEnd = offset + 12 + length;
    if (chunkEnd > data.length) {
      fail(`chunk ${type} overruns the file`);
    }
    const storedCrc = data.readUInt32BE(offset + 8 + length);
    const computed = crc32(data.subarray(offset + 4, offset + 8 + length));
    if (storedCrc !== computed) {
      fail(`chunk ${type} CRC mismatch`);
    }
    if (type === "IHDR") {
      if (length !== 13) fail("IHDR has the wrong length");
      const w = data.readUInt32BE(offset + 8);
      const h = data.readUInt32BE(offset + 12);
      if (w !== EXPECTED_W || h !== EXPECTED_H) {
        fail(`dimensions ${w}x${h}, expected ${EXPECTED_W}x${EXPECTED_H}`);
      }
      const bitDepth = data[offset + 16];
      const colorType = data[offset + 17];
      if (bitDepth !== 8 || (colorType !== 2 && colorType !== 6)) {
        fail(`unexpected IHDR bit depth ${bitDepth} / color type ${colorType}`);
      }
      sawIhdr = true;
    }
    if (type === "IEND") {
      sawIend = true;
      if (chunkEnd !== data.length) {
        fail("trailing bytes after IEND");
      }
      break;
    }
    offset = chunkEnd;
  }
  if (!sawIhdr) fail("no IHDR chunk");
  if (!sawIend) fail("no IEND chunk");
}

function main(): void {
  const here = dirname(fileURLToPath(import.meta.url));
  const source = join(here, "entry.png");
  const outDir = process.env.MAKEFUN_OUTPUT_DIR;
  if (!outDir) {
    throw new Error("MAKEFUN_OUTPUT_DIR is not set");
  }
  const data = readFileSync(source);
  validatePng(data);
  mkdirSync(outDir, { recursive: true });
  const target = join(outDir, "entry.png");
  writeFileSync(target, data);
  // Re-read what was written and confirm it is byte-identical.
  const written = readFileSync(target);
  if (!written.equals(data)) {
    throw new Error("written entry.png differs from the source");
  }
  console.log(`wrote ${target} (${data.length} bytes)`);
}

main();
