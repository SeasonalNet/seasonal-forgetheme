import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { spawnSync } from "node:child_process";
import test from "node:test";
import { check, files } from "../tools/check.mjs";

const css = async (mode) =>
  readFile(`custom/public/assets/css/theme-seasonal-${mode}.css`, "utf8");
function declarations(source) {
  return Object.fromEntries(
    [...source.matchAll(/(--[\w-]+):\s*([^;]+);/g)].map((m) => [
      m[1],
      m[2].trim(),
    ]),
  );
}
function color(vars, name) {
  const value = vars[name];
  if (!value) throw new Error(`Undefined variable ${name}`);
  return value.startsWith("var(") ? color(vars, value.slice(4, -1)) : value;
}
function luminance(hex) {
  const rgb = hex
    .replace("#", "")
    .match(/../g)
    .slice(0, 3)
    .map((v) => parseInt(v, 16) / 255);
  const channels = rgb.map((v) =>
    v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4,
  );
  return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
}
function contrast(a, b) {
  const values = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (values[0] + 0.05) / (values[1] + 0.05);
}

test("bundle inventory, URLs and native-template boundaries", check);
for (const mode of ["dark", "light"]) {
  test(`${mode}: complete neutral ramps, native semantics, and theme flags`, async () => {
    const source = await css(mode);
    const vars = declarations(source);
    assert(source.startsWith(`@import url("./theme-forgejo-${mode}.css");`));
    for (const family of ["primary", "secondary"]) {
      for (let i = 10; i <= 90; i += 10)
        assert(vars[`--color-${family}-alpha-${i}`]);
    }
    for (let i = 1; i <= 7; i++) {
      assert(vars[`--color-primary-dark-${i}`]);
      assert(vars[`--color-primary-light-${i}`]);
    }
    for (let i = 1; i <= 13; i++) assert(vars[`--color-secondary-dark-${i}`]);
    for (let i = 1; i <= 4; i++) assert(vars[`--color-secondary-light-${i}`]);
    assert.equal(vars["--is-dark-theme"], String(mode === "dark"));
    assert(source.includes(`color-scheme: ${mode};`));
    assert(
      !/--color-(?:diff|ansi|console|error|warning|success|red|green|yellow|blue)[\w-]*\s*:/.test(
        source,
      ),
    );
    assert.equal(
      vars["--sf-wordmark-light-display"],
      mode === "light" ? "block" : "none",
    );
  });
  test(`${mode}: measured text, control and action contrast`, async () => {
    const vars = declarations(await css(mode));
    for (const foreground of [
      "--color-text",
      "--color-text-light-2",
      "--color-text-light-3",
    ]) {
      for (const background of [
        "--color-body",
        "--color-box-header",
        "--color-menu",
      ]) {
        assert(
          contrast(color(vars, foreground), color(vars, background)) >= 4.5,
          `${mode} ${foreground}/${background}`,
        );
      }
    }
    for (const background of [
      "--color-primary",
      "--color-primary-hover",
      "--color-primary-active",
    ]) {
      assert(
        contrast(
          color(vars, "--color-primary-contrast"),
          color(vars, background),
        ) >= 4.5,
      );
    }
    assert(
      contrast(
        color(vars, "--color-input-border"),
        color(vars, "--color-input-background"),
      ) >= 3,
    );
    assert(
      contrast(color(vars, "--color-text"), color(vars, "--color-body")) >= 3,
    );
  });
}
test("original artwork is byte-preserved", async () => {
  const hashes = {
    "sn-header-bow.png":
      "2c7defaf1281fa737640afcf4fd7bc008b3fcca88e98125d549618788424c815",
    "sn-header-wob.png":
      "3cbb5f3e5aeae0d2d358b7cad674a8f95c9ebd40295717978665cf3f68eb1c09",
    "sn-newlog-bow.png":
      "7a4bd1ef6fba4fd76473ea526581d02eae0ee95c8cdb8f4de0e45ffb2cbdcbfe",
    "sn-newlog-wob.png":
      "61c8e41b234d48cb36b849940c1d64fd29f2aeade0f1e80e209e8d6378941e86",
  };
  for (const [name, digest] of Object.entries(hashes)) {
    assert.equal(
      createHash("sha256")
        .update(await readFile(`assets/source/${name}`))
        .digest("hex"),
      digest,
    );
  }
});
test("generated raster and embedded-raster SVG outputs are reproducible", () => {
  const result = spawnSync(
    process.env.UV || "uv",
    [
      "run",
      "--cache-dir",
      ".cache/uv",
      "--locked",
      "python",
      "tools/generate-assets.py",
      "--check",
    ],
    { encoding: "utf8" },
  );
  assert.equal(
    result.status,
    0,
    result.error?.message || result.stdout + result.stderr,
  );
});
test("no user or repository default avatars are replaced", async () => {
  const paths = await files("custom/public/assets/img");
  assert(!paths.some((p) => /avatar_default|repo_default/.test(p)));
});
test("SPA footer preserves native controls without stock separator classes", async () => {
  const footer = await readFile(
    "custom/templates/base/footer_content.tmpl",
    "utf8",
  );
  for (const native of [
    "{{if ShowFooterPoweredBy}}",
    "{{if (or .ShowFooterVersion .PageIsAdmin)}}",
    "{{if and .TemplateLoadTimes ShowFooterTemplateLoadTime}}",
    "{{if .EnableSwagger}}",
    "{{AssetUrlPrefix}}/licenses.txt",
    "{{AppSubUrl}}/api/swagger",
    "{{range .AllLangs}}",
    'data-url="{{AppSubUrl}}/?lang={{.Lang}}"',
    'aria-label="Language"',
    '<input type="hidden" name="language" value="{{ctx.Locale.Lang}}">',
    'data-value="{{.Lang}}"',
    'class="sf-copyright" lang="en">© {{.PageStartTime.Year}} SeasonalNet',
    'class="sf-service-label" lang="en">SeasonalNet web services',
    '{{template "custom/extra_links_footer" .}}',
  ])
    assert(footer.includes(native), native);
  assert(!/class="(?:page-footer|right-links|left-links)"/.test(footer));
  assert(
    footer.includes(
      "https://git.seasonalnet.org/SeasonalNet/seasonal-forgetheme",
    ),
  );
  assert(footer.includes("forgejo-black.png"));
  assert(footer.includes("forgejo-white.png"));
  assert(footer.includes("https://creativecommons.org/licenses/by-sa/4.0/"));
});
test("head hook has a bundle-specific cache key", async () => {
  const head = await readFile("custom/templates/custom/header.tmpl", "utf8");
  assert(
    head.includes("{{AssetUrlPrefix}}/css/seasonalforge.css?v=0.1.0-footer4"),
  );
});
test("pinned upstream inventory covers overridden template dependencies", async () => {
  const lock = JSON.parse(await readFile("upstream.lock.json"));
  assert.equal(lock.version, "15.0.15");
  assert.equal(lock.linux_amd64_sha256.length, 64);
  for (const name of [
    "templates/home.tmpl",
    "templates/base/head_navbar.tmpl",
    "templates/base/head_style.tmpl",
    "templates/base/footer_content.tmpl",
  ]) {
    assert.match(lock.files[name], /^[a-f0-9]{64}$/);
  }
});
