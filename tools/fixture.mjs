import { spawn, spawnSync } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import { createWriteStream } from "node:fs";
import {
  chmod,
  cp,
  mkdir,
  mkdtemp,
  readFile,
  rm,
  writeFile,
} from "node:fs/promises";
import { tmpdir, userInfo } from "node:os";
import { resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import { subpathProxy } from "./subpath-proxy.mjs";

const root = fileURLToPath(new URL("../", import.meta.url));
const version = "15.0.15";
const digest =
  "aa6bd5f5705836f849205bf9784a57e6beb44320b6ba3f0cb7c6174ca7d64921";
const port = 3218;
const subUrl = process.env.FORGEJO_SUB_URL || "";
if (!["", "/forge"].includes(subUrl))
  throw new Error("Fixture supports only root or /forge");
const theme = process.env.FORGEJO_TEST_THEME || "seasonal-dark";
if (!["seasonal-dark", "seasonal-light"].includes(theme))
  throw new Error("Invalid fixture theme");
const base = `http://127.0.0.1:${port}${subUrl}`;
const cache = join(root, ".cache");
await mkdir(cache, { recursive: true });
let binary = process.env.FORGEJO_BINARY
  ? resolve(process.env.FORGEJO_BINARY)
  : join(cache, "forgejo-15.0.15-linux-amd64");
if (!process.env.FORGEJO_BINARY) {
  if (process.platform !== "linux" || process.arch !== "x64") {
    throw new Error(
      "Set FORGEJO_BINARY to a local Forgejo 15.0.15 binary on this platform",
    );
  }
  let data;
  try {
    data = await readFile(binary);
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    const response = await fetch(
      `https://codeberg.org/forgejo/forgejo/releases/download/v${version}/forgejo-${version}-linux-amd64`,
    );
    if (!response.ok)
      throw new Error(`Forgejo download failed: ${response.status}`);
    data = Buffer.from(await response.arrayBuffer());
    if (createHash("sha256").update(data).digest("hex") !== digest)
      throw new Error("Forgejo checksum mismatch");
    await writeFile(binary, data, { mode: 0o700 });
  }
  if (createHash("sha256").update(data).digest("hex") !== digest)
    throw new Error("Cached Forgejo checksum mismatch");
  await chmod(binary, 0o700);
}
const actual = spawnSync(binary, ["--version"], { encoding: "utf8" });
if (
  actual.status !== 0 ||
  !actual.stdout.toLowerCase().includes(`forgejo version ${version}`)
) {
  throw new Error(
    `Expected Forgejo ${version}: status=${actual.status} signal=${actual.signal} error=${actual.error?.message || "none"} stderr=${actual.stderr || ""} stdout=${actual.stdout || ""}`,
  );
}
const state = await mkdtemp(join(tmpdir(), "seasonalforge-fixture-"));
const artifacts = join(root, ".artifacts");
await mkdir(artifacts, { recursive: true });
const log = createWriteStream(join(artifacts, "forgejo.log"), { mode: 0o600 });
const custom = join(state, "custom");
await cp(join(root, "custom"), custom, { recursive: true });
const config = join(state, "app.ini");
await writeFile(
  config,
  `APP_NAME = SeasonalForge
RUN_MODE = prod
RUN_USER = ${userInfo().username}
[server]
PROTOCOL = http
HTTP_ADDR = 127.0.0.1
HTTP_PORT = ${subUrl ? port + 1 : port}
ROOT_URL = ${base}/
DISABLE_SSH = true
APP_DATA_PATH = ${state}/data
OFFLINE_MODE = true
[database]
DB_TYPE = sqlite3
PATH = ${state}/forgejo.db
[repository]
ROOT = ${state}/repositories
[security]
INSTALL_LOCK = true
SECRET_KEY = ${randomBytes(32).toString("hex")}
INTERNAL_TOKEN = ${randomBytes(32).toString("hex")}
[service]
DISABLE_REGISTRATION = true
[ui]
DEFAULT_THEME = ${theme}
THEMES = seasonal-dark,seasonal-light,forgejo-dark,forgejo-light,catppuccin-mocha-maroon
[ui.meta]
AUTHOR = SeasonalNet
DESCRIPTION = SeasonalNet’s public software forge.
[log]
MODE = console
LEVEL = Warn
[mailer]
ENABLED = false
[actions]
ENABLED = true
[session]
PROVIDER = memory
`,
  { mode: 0o600 },
);
const common = [
  "--work-path",
  state,
  "--custom-path",
  custom,
  "--config",
  config,
];
const env = {
  ...process.env,
  HOME: state,
  GIT_CONFIG_NOSYSTEM: "1",
  GIT_CONFIG_GLOBAL: join(state, "gitconfig"),
};
let server;
let proxy;
let cleaned = false;
async function cleanup() {
  if (cleaned) return;
  cleaned = true;
  if (server && server.exitCode === null) {
    server.kill("SIGTERM");
    await new Promise((resolve) => server.once("exit", resolve));
  }
  if (proxy) await new Promise((resolve) => proxy.close(resolve));
  log.end();
  await rm(state, { recursive: true, force: true });
  await rm(join(artifacts, "fixture.json"), { force: true });
}
process.once("SIGTERM", () => cleanup().then(() => process.exit(0)));
process.once("SIGINT", () => cleanup().then(() => process.exit(0)));
try {
  const migration = spawnSync(binary, [...common, "migrate"], {
    env,
    encoding: "utf8",
  });
  if (migration.status !== 0)
    throw new Error(
      `Disposable Forgejo migration failed: status=${migration.status} signal=${migration.signal} error=${migration.error?.message || "none"} stderr=${migration.stderr || ""} stdout=${migration.stdout || ""}`,
    );
  const password = randomBytes(24).toString("hex");
  const admin = spawnSync(
    binary,
    [
      ...common,
      "admin",
      "user",
      "create",
      "--username",
      "theme-reviewer",
      "--email",
      "reviewer@example.invalid",
      "--password",
      password,
      "--admin",
      "--must-change-password=false",
    ],
    { env, encoding: "utf8" },
  );
  if (admin.status !== 0)
    throw new Error(
      `Disposable admin creation failed: status=${admin.status} signal=${admin.signal} error=${admin.error?.message || "none"} stderr=${admin.stderr || ""} stdout=${admin.stdout || ""}`,
    );
  server = spawn(binary, [...common, "web"], {
    env,
    stdio: ["ignore", "pipe", "pipe"],
  });
  server.stdout.pipe(log);
  server.stderr.pipe(log);
  if (subUrl) {
    proxy = subpathProxy(port + 1);
    await new Promise((resolve, reject) => {
      proxy.once("error", reject);
      proxy.listen(port, "127.0.0.1", resolve);
    });
  }
  let ready = false;
  for (let i = 0; i < 100; i++) {
    if (server.exitCode !== null)
      throw new Error("Fixture server exited; inspect .artifacts/forgejo.log");
    try {
      const response = await fetch(`${base}/api/v1/version`);
      if (response.ok) {
        ready = true;
        break;
      }
    } catch (error) {
      if (!["ECONNREFUSED", "UND_ERR_SOCKET"].includes(error.cause?.code))
        throw error;
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  if (!ready) throw new Error("Fixture readiness deadline exceeded");
  const auth = `Basic ${Buffer.from(`theme-reviewer:${password}`).toString("base64")}`;
  async function api(path, body, method = "POST") {
    const response = await fetch(`${base}/api/v1${path}`, {
      method,
      headers: { Authorization: auth, "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!response.ok)
      throw new Error(
        `Seed ${method} ${path}: ${response.status} ${await response.text()}`,
      );
    return response.json();
  }
  await api("/user/repos", {
    name: "theme-fixture",
    auto_init: true,
    default_branch: "main",
    description: "Disposable theme integration fixture",
  });
  await api("/user/repos", {
    name: "empty-fixture",
    private: false,
    auto_init: false,
  });
  await api("/user/repos", {
    name: "private-fixture",
    private: true,
    auto_init: true,
  });
  const repo = "/repos/theme-reviewer/theme-fixture";
  await api(`${repo}/contents/example.py`, {
    branch: "main",
    message: "Add code fixture",
    content: Buffer.from(
      'def greet(name):\n    # A readable syntax sample\n    return f"Hello, {name}"\n',
    ).toString("base64"),
  });
  await api(`${repo}/issues`, {
    title: "Check long names, empty states and keyboard navigation",
    body: "This is disposable test content, not a production claim.",
  });
  await api(`${repo}/branches`, {
    old_branch_name: "main",
    new_branch_name: "review",
  });
  const file = await api(
    `${repo}/contents/example.py?ref=review`,
    undefined,
    "GET",
  );
  await api(
    `${repo}/contents/example.py`,
    {
      branch: "review",
      sha: file.sha,
      message: "Change greeting",
      content: Buffer.from(
        'def greet(name):\n    return f"Welcome, {name}!"\n',
      ).toString("base64"),
    },
    "PUT",
  );
  await api(`${repo}/pulls`, {
    base: "main",
    head: "review",
    title: "Review the greeting diff",
    body: "A disposable pull request for unified and split diff views.",
  });
  const thirdParty = join(cache, "theme-catppuccin-mocha-maroon.css");
  try {
    const data = await readFile(thirdParty);
    if (
      createHash("sha256").update(data).digest("hex") !==
      "1d4850b929dcaec396358912550a50684565397f7877c2df2d2f49e767004e16"
    ) {
      throw new Error("Catppuccin fixture CSS checksum mismatch");
    }
    await cp(
      thirdParty,
      join(custom, "public/assets/css/theme-catppuccin-mocha-maroon.css"),
    );
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    throw new Error(
      "Missing .cache/theme-catppuccin-mocha-maroon.css; see docs/deployment.md for fixture preparation",
    );
  }
  await writeFile(
    join(artifacts, "fixture.json"),
    JSON.stringify({ base, username: "theme-reviewer", password }),
    { mode: 0o600 },
  );
  await writeFile(
    join(custom, "public/assets/sf-fixture-ready.txt"),
    "Disposable fixture ready\n",
  );
  process.stdout.write(`Disposable Forgejo ready at ${base}\n`);
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.once("exit", (code) =>
      code === 0 ? resolve() : reject(new Error(`Forgejo exited ${code}`)),
    );
  });
} finally {
  await cleanup();
}
