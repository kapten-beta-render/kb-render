#!/usr/bin/env node
// Render one zero-based [first,last) frame range of a HyperFrames project to a
// lossless PNG sequence and write a per-frame pixel digest list.
//
// Why pixels and not mp4 bytes: x264 and threading differ harmlessly between
// machines, so two faithful renders produce different mp4 files. The decoded
// RGBA of a frame is the thing the renderer actually decided, and it is
// identical across machines when the port is faithful (same HyperFrames
// version, same pinned Chrome build, same committed font bytes).
//
// Usage:
//   node hf/render-shard.mjs --project hf/proof-scene --first 0 --last 30 \
//     --fps 30 --resolution landscape --out /tmp/frames --hashes frames_00.sha256
//
// Prints one line per frame to the hashes file ("<frame> <sha256>") and a
// single "HF_DIGEST <sha256> <count>" line to stdout.

import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (!a.startsWith("--")) continue;
    const key = a.slice(2);
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) {
      out[key] = "true";
    } else {
      out[key] = next;
      i += 1;
    }
  }
  return out;
}

const args = parseArgs(process.argv.slice(2));
const project = args.project ?? ".";
const first = Number(args.first ?? 0);
const last = Number(args.last ?? 0);
const fps = Number(args.fps ?? 30);
const resolution = args.resolution ?? "landscape";
const workers = String(args.workers ?? 1);
const outDir = path.resolve(args.out ?? "frames");
const hashesPath = path.resolve(args.hashes ?? `frames_${first}.sha256`);
const hfBin = path.resolve(args.hyperframes ?? "./node_modules/.bin/hyperframes");

if (!Number.isInteger(first) || !Number.isInteger(last) || last <= first) {
  console.error(`bad range ${first}..${last}`);
  process.exit(2);
}

const expected = last - first;
const startSec = (first / fps).toFixed(9);
const endSec = (last / fps).toFixed(9);

fs.rmSync(outDir, { recursive: true, force: true });
fs.mkdirSync(outDir, { recursive: true });

// 1. Render the range. png-sequence is lossless and needs no encoder.
const render = spawnSync(
  hfBin,
  [
    "render",
    project,
    "--format", "png-sequence",
    "--start", startSec,
    "--end", endSec,
    "--fps", String(fps),
    "--resolution", resolution,
    "--workers", workers,
    "--no-browser-gpu",
    "-o", outDir,
  ],
  { stdio: "inherit" },
);
if (render.status !== 0) {
  console.error(`hyperframes render exited ${render.status}`);
  process.exit(render.status ?? 1);
}

// 2. Frames land as frame_000001.png ...; order them numerically.
const pngs = fs
  .readdirSync(outDir)
  .filter((f) => f.endsWith(".png"))
  .sort((a, b) => {
    const na = Number(a.match(/(\d+)\.png$/)?.[1] ?? 0);
    const nb = Number(b.match(/(\d+)\.png$/)?.[1] ?? 0);
    return na - nb;
  });

if (pngs.length !== expected) {
  console.error(`frame count mismatch: rendered ${pngs.length}, expected ${expected}`);
  process.exit(3);
}

// 3. Hash the decoded RGBA of every frame. PNG decoding is lossless, so the
//    digest does not depend on the PNG encoder or on ffmpeg's build. One ffmpeg
//    process decodes the whole sequence and the stream is cut at frame size.
function pngSize(file) {
  const b = fs.readFileSync(file).subarray(16, 24);
  return { width: b.readUInt32BE(0), height: b.readUInt32BE(4) };
}

const { width, height } = pngSize(path.join(outDir, pngs[0]));
const frameBytes = width * height * 4;
const pattern = path.join(outDir, pngs[0].replace(/\d+\.png$/, "%06d.png"));

const lines = await new Promise((resolve, reject) => {
  const ff = spawn("ffmpeg", [
    "-v", "error", "-start_number", String(Number(pngs[0].match(/(\d+)\.png$/)?.[1] ?? 1)),
    "-i", pattern, "-f", "rawvideo", "-pix_fmt", "rgba", "-",
  ], { stdio: ["ignore", "pipe", "pipe"] });
  const out = [];
  let buf = Buffer.alloc(0);
  let stderr = "";
  ff.stdout.on("data", (chunk) => {
    buf = Buffer.concat([buf, chunk]);
    while (buf.length >= frameBytes) {
      const frame = buf.subarray(0, frameBytes);
      buf = buf.subarray(frameBytes);
      out.push(`${first + out.length} ${createHash("sha256").update(frame).digest("hex")}`);
    }
  });
  ff.stderr.on("data", (c) => { stderr += c.toString(); });
  ff.on("error", reject);
  ff.on("close", (code) => {
    if (code !== 0) return reject(new Error(`ffmpeg ${code}: ${stderr.slice(0, 400)}`));
    if (out.length !== expected) return reject(new Error(`hashed ${out.length} frames, expected ${expected}`));
    resolve(out);
  });
});

fs.mkdirSync(path.dirname(hashesPath), { recursive: true });
fs.writeFileSync(hashesPath, lines.join("\n") + "\n");
const fileDigest = createHash("sha256").update(lines.join("\n") + "\n").digest("hex");
console.log(`HF_DIGEST ${fileDigest} ${lines.length}`);
