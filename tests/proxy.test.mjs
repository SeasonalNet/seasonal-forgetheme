import assert from "node:assert/strict";
import { createServer } from "node:http";
import { once } from "node:events";
import test from "node:test";
import { subpathProxy } from "../tools/subpath-proxy.mjs";

async function listen(server) {
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  return server.address().port;
}
async function close(server) {
  server.closeAllConnections();
  await new Promise((resolve) => server.close(resolve));
}

test("fixture proxy strips only /forge and preserves query/body", async () => {
  const upstream = createServer(async (request, response) => {
    let body = "";
    for await (const chunk of request) body += chunk;
    response.setHeader("Content-Type", "application/json");
    response.end(
      JSON.stringify({ url: request.url, method: request.method, body }),
    );
  });
  const upstreamPort = await listen(upstream);
  const proxy = subpathProxy(upstreamPort);
  try {
    const port = await listen(proxy);
    const response = await fetch(
      `http://127.0.0.1:${port}/forge/user/theme?x=1`,
      {
        method: "POST",
        body: "theme=seasonal-light",
      },
    );
    assert.equal(response.status, 200);
    assert.deepEqual(await response.json(), {
      url: "/user/theme?x=1",
      method: "POST",
      body: "theme=seasonal-light",
    });
    const rejected = await fetch(`http://127.0.0.1:${port}/forge-other`);
    assert.equal(rejected.status, 404);
    const redirected = await fetch(`http://127.0.0.1:${port}/forge`, {
      redirect: "manual",
    });
    assert.equal(redirected.status, 307);
    assert.equal(redirected.headers.get("location"), "/forge/");
  } finally {
    await close(proxy);
    await close(upstream);
  }
});
