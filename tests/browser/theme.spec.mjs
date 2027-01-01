import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFile } from "node:fs/promises";

const defaultTheme = process.env.FORGEJO_TEST_THEME || "seasonal-dark";
test.setTimeout(120000);
let credentials;
test.beforeAll(async () => {
  credentials = JSON.parse(await readFile(".artifacts/fixture.json", "utf8"));
});
test.beforeEach(async ({ page }) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("response", (response) => {
    if (/\/assets\//.test(response.url()) && response.status() >= 400) {
      errors.push(`Asset ${response.status()}: ${response.url()}`);
    }
  });
  page.fixtureErrors = errors;
});
test.afterEach(async ({ page }) => {
  expect(page.fixtureErrors).toEqual([]);
});

async function goto(page, path) {
  const response = await page.goto(credentials.base + path);
  expect(response.status()).toBeLessThan(400);
  await expect(page.locator("#navbar")).toBeVisible();
  await expect(page.locator('link[href*="seasonalforge.css"]')).toHaveCount(1);
}
async function login(page) {
  await goto(page, "/user/login");
  await page.locator('input[name="user_name"]').fill(credentials.username);
  await page.locator('input[name="password"]').fill(credentials.password);
  await page
    .locator('form button[type="submit"], form .ui.primary.button')
    .first()
    .click();
  await expect(
    page.locator('#navbar a[href$="/notifications"]').first(),
  ).toBeAttached();
}
async function selectTheme(page, theme) {
  await goto(page, "/user/settings/appearance");
  await page.locator("#ui").click();
  await page.locator(`#ui .item[data-value="${theme}"]`).click();
  await page.locator('form[action$="/theme"] button').click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
}
async function noOverflow(page) {
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
}

test("anonymous homepage, native links, metadata and raster-in-SVG logo", async ({
  page,
}) => {
  await goto(page, "/");
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    defaultTheme,
  );
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "SeasonalForge",
  );
  await expect(page.locator(".sf-description")).toHaveText(
    "SeasonalNet’s public software forge.",
  );
  await expect(
    page.locator(
      defaultTheme === "seasonal-dark"
        ? ".sf-wordmark-dark"
        : ".sf-wordmark-light",
    ),
  ).toBeVisible();
  await expect(
    page.locator(
      defaultTheme === "seasonal-dark"
        ? ".sf-wordmark-light"
        : ".sf-wordmark-dark",
    ),
  ).toBeHidden();
  await expect(page.locator('meta[name="description"]')).toHaveAttribute(
    "content",
    "SeasonalNet’s public software forge.",
  );
  const navbarLogo = await page
    .locator("#navbar-logo")
    .evaluate((logo) => getComputedStyle(logo, "::after").backgroundImage);
  expect(navbarLogo).toContain(
    defaultTheme === "seasonal-dark" ? "logo-dark.svg" : "logo-light.svg",
  );
  for (const asset of [
    "favicon.svg",
    "favicon.png",
    "logo.png",
    "logo-dark.svg",
    "logo-light.svg",
    "apple-touch-icon.png",
  ]) {
    const response = await page.request.get(
      credentials.base + "/assets/img/" + asset,
    );
    expect(response.ok()).toBe(true);
  }
  const violations = await new AxeBuilder({ page })
    .include(".sf-home")
    .analyze();
  expect(violations.violations).toEqual([]);
  await page.getByRole("link", { name: "Browse repositories" }).click();
  await expect(page).toHaveURL(/\/explore\/repos$/);
  await page.goBack();
  await page
    .locator(".sf-actions")
    .getByRole("link", { name: "Sign in" })
    .click();
  await expect(page.locator('input[name="user_name"]')).toBeVisible();
});

test("homepage reflow, keyboard focus, forced colors and zoom-equivalent viewport", async ({
  page,
}) => {
  for (const width of [360, 768, 1440, 720]) {
    await page.setViewportSize({ width, height: 900 });
    await goto(page, "/");
    await noOverflow(page);
    await expect(page.locator(".sf-context")).toHaveCount(0);
    const columns = await page
      .locator(".sf-footer-grid")
      .evaluate(
        (grid) => getComputedStyle(grid).gridTemplateColumns.split(" ").length,
      );
    expect(columns).toBe(width < 640 ? 1 : width < 1024 ? 2 : 4);
    const logoBox = await page.locator("#navbar-logo").boundingBox();
    expect(logoBox.x).toBeLessThan(24);
    await expect(page.locator("#navbar-logo img")).toHaveCSS("width", "36px");
    const gap = await page
      .locator(".sf-footer-links")
      .first()
      .evaluate((links) => parseFloat(getComputedStyle(links).rowGap));
    expect(gap).toBe(3);
    await expect(page.locator(".sf-footer-links a").first()).toHaveCSS(
      "min-height",
      width >= 1024 ? "28px" : "44px",
    );
    await expect(page.locator(".sf-copyright")).toHaveText(
      /^© \d{4} SeasonalNet$/,
    );
    await expect(
      page.locator(".sf-footer-controls .sf-service-label"),
    ).toHaveText("SeasonalNet web services");
    if (width >= 1024) {
      const copyright = await page.locator(".sf-copyright").boundingBox();
      const services = await page.locator(".sf-service-label").boundingBox();
      expect(copyright.x + copyright.width).toBeLessThan(services.x);
    }
    await page.screenshot({
      path: `.artifacts/home-${defaultTheme}-${width}.png`,
      fullPage: true,
    });
  }
  await page.setViewportSize({ width: 1440, height: 900 });
  await goto(page, "/");
  await page.keyboard.press("Tab");
  await expect(page.locator("#navbar-logo")).toBeFocused();
  await page.locator(".sf-action-primary").focus();
  expect(
    await page
      .locator(".sf-action-primary")
      .evaluate((el) => getComputedStyle(el).outlineStyle),
  ).toBe("solid");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/explore\/repos$/);
  await goto(page, "/");
  await page.emulateMedia({ forcedColors: "active", reducedMotion: "reduce" });
  await expect(page.locator(".sf-wordmark-light")).toBeVisible();
  await noOverflow(page);
});

test("SPA footer retains native controls and theme-aware attribution", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 900 });
  await goto(page, "/");
  const footer = page.locator(".sf-footer");
  await expect(footer.getByRole("heading")).toHaveText([
    "Links",
    "Policies",
    "Notes",
  ]);
  await expect(
    footer.getByRole("link", { name: "with modifications" }),
  ).toHaveAttribute(
    "href",
    "https://git.seasonalnet.org/SeasonalNet/seasonal-forgetheme",
  );
  await expect(
    footer.locator(
      defaultTheme === "seasonal-dark"
        ? ".sf-forgejo-dark"
        : ".sf-forgejo-light",
    ),
  ).toBeVisible();
  await expect(
    footer.getByRole("link", { name: "API", exact: true }),
  ).toHaveAttribute("href", /\/api\/swagger$/);
  await expect(
    footer.getByRole("link", { name: "Licenses", exact: true }),
  ).toHaveAttribute("href", /\/assets\/licenses.txt$/);
  const language = footer.getByRole("combobox", {
    name: "Language",
    exact: true,
  });
  const auditFooter = async () => {
    const violations = await new AxeBuilder({ page })
      .include(".sf-footer")
      .analyze();
    expect(violations.violations).toEqual([]);
  };
  await expect(language).toBeVisible();
  await expect(language).toHaveAttribute("aria-haspopup", "listbox");
  await expect(footer.locator(".language-menu")).toBeHidden();
  await auditFooter();
  await language.click();
  await expect(footer.getByRole("listbox")).toBeVisible();
  await expect(footer.getByRole("option").first()).toHaveAttribute(
    "data-url",
    /\/\?lang=/,
  );
  await noOverflow(page);
  await auditFooter();
  await page.keyboard.press("Escape");
  await expect(footer.locator(".language-menu")).toBeHidden();
  await auditFooter();
  await language.click();
  await footer.locator('.language-menu a[lang="de-DE"]').click();
  await expect(page.locator("html")).toHaveAttribute("lang", "de-DE");
  await expect(footer).toBeVisible();
});

test.describe("touch footer targets", () => {
  test.use({ hasTouch: true, viewport: { width: 1440, height: 900 } });
  test("wide touch screens retain 44px footer link boxes", async ({ page }) => {
    await goto(page, "/");
    await expect(page.locator(".sf-footer-links a").first()).toHaveCSS(
      "min-height",
      "44px",
    );
    await noOverflow(page);
  });
});

test("native mobile menu retains site links and login", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await goto(page, "/");
  await page.getByRole("button", { name: "Toggle menu", exact: true }).click();
  await expect(
    page.locator("#navbar .sf-portal").filter({ hasText: "Docs" }),
  ).toBeVisible();
  await expect(page.locator('#navbar a[href*="/user/login"]')).toBeVisible();
  await noOverflow(page);
});

test("private repository is not visible anonymously and missing pages retain branded shell", async ({
  page,
}) => {
  const privatePage = await page.goto(
    credentials.base + "/theme-reviewer/private-fixture",
  );
  expect(privatePage.status()).toBe(404);
  const missing = await page.goto(credentials.base + "/missing-theme-page");
  expect(missing.status()).toBe(404);
  await expect(page.locator("#navbar")).toBeVisible();
  await expect(page.locator(".sf-footer-link")).toHaveCount(3);
});

for (const theme of ["seasonal-dark", "seasonal-light"]) {
  test(`${theme}: native settings persist, repository/diff/editor paths render`, async ({
    page,
  }) => {
    await login(page);
    await selectTheme(page, theme);
    for (const path of [
      "/",
      "/explore/repos",
      "/theme-reviewer/theme-fixture",
      "/theme-reviewer/theme-fixture/src/branch/main/example.py",
      "/theme-reviewer/theme-fixture/issues/1",
      "/theme-reviewer/theme-fixture/pulls/2",
      "/theme-reviewer/theme-fixture/pulls/2/files",
      "/theme-reviewer/theme-fixture/pulls/2/files?style=split",
      "/theme-reviewer/theme-fixture/_edit/main/example.py",
      "/theme-reviewer/theme-fixture/settings",
      "/theme-reviewer/theme-fixture/actions",
      "/theme-reviewer/empty-fixture",
      "/theme-reviewer/private-fixture",
      "/notifications",
    ]) {
      await goto(page, path);
      await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
      await page.screenshot({
        path: `.artifacts/${theme}-${path.replaceAll(/[^a-z0-9]/gi, "-") || "dashboard"}.png`,
        fullPage: true,
      });
    }
    await goto(
      page,
      "/theme-reviewer/theme-fixture/src/branch/main/example.py",
    );
    await expect(page.locator(".chroma").first()).toBeVisible();
    await page.setViewportSize({ width: 360, height: 800 });
    await noOverflow(page);
    await page.setViewportSize({ width: 1440, height: 900 });
    await goto(page, "/theme-reviewer/theme-fixture");
    await page
      .locator(
        '#navbar .navbar-right details summary[aria-label^="Profile and settings"]:visible',
      )
      .click();
    await expect(
      page.locator('#navbar a[href$="/user/settings"]'),
    ).toBeVisible();
  });
}
test("retained Catppuccin theme loads branded logo without neutral-palette overrides", async ({
  page,
}) => {
  await login(page);
  await selectTheme(page, "catppuccin-mocha-maroon");
  await goto(page, "/theme-reviewer/theme-fixture");
  await expect(page.locator("#navbar-logo img")).toBeVisible();
  expect(
    await page
      .locator("#navbar-logo img")
      .evaluate((img) => img.complete && img.naturalWidth === 512),
  ).toBe(true);
  await page.screenshot({
    path: ".artifacts/retained-catppuccin.png",
    fullPage: true,
  });
});
