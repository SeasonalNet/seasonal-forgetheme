import { createServer, request } from "node:http";

export function subpathProxy(upstreamPort) {
  return createServer((incoming, outgoing) => {
    if (incoming.url === "/forge") {
      outgoing.writeHead(307, { Location: "/forge/" }).end();
      return;
    }
    if (!incoming.url.startsWith("/forge/")) {
      outgoing.writeHead(404).end("Fixture subpath not found");
      return;
    }
    const upstream = request(
      {
        hostname: "127.0.0.1",
        port: upstreamPort,
        path: incoming.url.slice("/forge".length),
        method: incoming.method,
        headers: { ...incoming.headers, "x-forwarded-proto": "http" },
      },
      (response) => {
        outgoing.writeHead(response.statusCode, response.headers);
        response.pipe(outgoing);
      },
    );
    upstream.on("error", () => {
      if (!outgoing.headersSent) outgoing.writeHead(502);
      outgoing.end("Disposable fixture upstream unavailable");
    });
    incoming.pipe(upstream);
  });
}
