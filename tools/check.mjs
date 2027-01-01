import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import { join } from "node:path";

export async function files(directory) {
  const result = [];
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isSymbolicLink()) throw new Error(`No bundle symlinks: ${path}`);
    if (entry.isDirectory()) result.push(...(await files(path)));
    else result.push(path);
  }
  return result.sort();
}

export async function check() {
  const templates = (await files("custom/templates")).map((p) =>
    p.replaceAll("\\", "/"),
  );
  assert.deepEqual(templates, [
    "custom/templates/base/footer_content.tmpl",
    "custom/templates/custom/extra_links.tmpl",
    "custom/templates/custom/extra_links_footer.tmpl",
    "custom/templates/custom/header.tmpl",
    "custom/templates/home.tmpl",
  ]);
  for (const file of await files("custom")) {
    if (!/\.(css|tmpl|svg)$/.test(file)) continue;
    const source = await readFile(file, "utf8");
    assert(
      !/<script|on(?:click|load|error)\s*=|javascript:|SafeHTML|DumpVar/i.test(
        source,
      ),
      `Unsafe/runtime script in ${file}`,
    );
    assert(!source.includes("—"), `Unexpected em dash: ${file}`);
    if (file.endsWith(".css")) {
      assert(
        !/@import\s+(?:url\()?["']?https?:/i.test(source),
        `Remote CSS in ${file}`,
      );
      assert(
        !/filter:\s*grayscale|overflow-x:\s*hidden|--fonts-monospace\s*:/.test(
          source,
        ),
        `Native content override: ${file}`,
      );
      for (const url of source.matchAll(/url\(["']?([^"')]+)["']?\)/g)) {
        assert(
          /^(?:\.\/theme-forgejo-(?:dark|light)\.css|\.\.\/img\/logo-(?:dark|light)\.svg)$/.test(
            url[1],
          ),
          `Unexpected CSS URL: ${url[1]}`,
        );
      }
    }
  }
  const manifest = JSON.parse(await readFile("package.json", "utf8"));
  assert(
    !("version" in manifest),
    "Version must be Git-derived, not in package.json",
  );
  const config = await readFile("config/app.ini.example", "utf8");
  assert(
    !/^THEMES\s*=/m.test(config),
    "Do not replace the operator's themes list",
  );
  assert(!/SECRET|TOKEN|PASSWORD/.test(config), "Do not ship credentials");
  const home = await readFile("custom/templates/home.tmpl", "utf8");
  assert(
    home.includes('{{template "base/head" .}}') &&
      home.includes('{{template "base/footer" .}}'),
  );
  assert.equal((home.match(/<main\b/g) || []).length, 1);
  assert.equal((home.match(/<h1\b/g) || []).length, 1);
  assert(home.includes("{{AppSubUrl}}/explore/repos"));
  assert(home.includes("{{if not .IsSigned}}"));
  for (const image of home.matchAll(/<img\b[^>]+>/g)) {
    assert(
      /\balt=/.test(image[0]) &&
        /\bwidth=/.test(image[0]) &&
        /\bheight=/.test(image[0]),
    );
  }
  process.stdout.write("Bundle static checks passed\n");
}

if (
  process.argv[1]?.endsWith("/check.mjs") ||
  process.argv[1] === "tools/check.mjs"
)
  await check();
