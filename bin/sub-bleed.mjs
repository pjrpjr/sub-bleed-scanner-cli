#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const scriptPath = resolve(dirname(fileURLToPath(import.meta.url)), "..", "sub_bleed_scanner.py");
const args = [scriptPath, ...process.argv.slice(2)];

for (const bin of ["python3", "python"]) {
  const res = spawnSync(bin, args, { stdio: "inherit" });
  if (res.error) {
    if (res.error.code === "ENOENT") {
      continue;
    }
    console.error(`Failed to launch ${bin}: ${res.error.message}`);
    process.exit(1);
  }
  if (res.signal) {
    process.kill(process.pid, res.signal);
  }
  process.exit(res.status ?? 0);
}

console.error("Error: Python 3.10+ is required to run sub-bleed (could not find `python3` or `python` in PATH).");
process.exit(1);
