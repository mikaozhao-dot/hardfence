#!/usr/bin/env node
/**
 * hardfence zero-dependency npx launcher.
 * Spawns local Python 3 stdlib engine directly — zero telemetry, zero network calls.
 */

import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const rootDir = resolve(__dirname, "..");
const cliScript = resolve(rootDir, "hardfence_cli.py");

function findPython() {
  const candidates = process.platform === "win32" ? ["python", "python3", "py"] : ["python3", "python"];
  for (const bin of candidates) {
    const check = spawnSync(bin, ["--version"], { encoding: "utf8" });
    if (check.status === 0) return bin;
  }
  return null;
}

const pythonBin = findPython();
if (!pythonBin) {
  console.error("hardfence requires Python 3.11+ (pure stdlib, zero pip packages).");
  process.exit(1);
}

const env = {
  ...process.env,
  PYTHONPATH: process.env.PYTHONPATH ? `${rootDir}${process.platform === "win32" ? ";" : ":"}${process.env.PYTHONPATH}` : rootDir,
};

const result = spawnSync(pythonBin, [cliScript, ...process.argv.slice(2)], {
  stdio: "inherit",
  env,
});

process.exit(result.status ?? 1);
