import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";

const lock = JSON.parse(
  await readFile(new URL("../upstream.lock.json", import.meta.url)),
);
for (const [path, expected] of Object.entries(lock.files)) {
  const response = await fetch(
    `https://codeberg.org/forgejo/forgejo/raw/tag/v${lock.version}/${path}`,
  );
  if (!response.ok)
    throw new Error(`Upstream ${path}: HTTP ${response.status}`);
  const actual = createHash("sha256")
    .update(Buffer.from(await response.arrayBuffer()))
    .digest("hex");
  if (actual !== expected) throw new Error(`Upstream drift: ${path}`);
  process.stdout.write(`Verified ${path}\n`);
}
