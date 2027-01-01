FROM mcr.microsoft.com/playwright:v1.66.1-noble

USER root
RUN apt-get update \
    && apt-get install --no-install-recommends -y git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN node -e 'if (Number(process.versions.node.split(".")[0]) < 24) throw new Error("Browser image requires Node.js 24+")' \
    && npm install --global --no-fund --no-audit pnpm@12.31.0
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /workspace
RUN mkdir -p /workspace/.input-cache \
    && chown pwuser:pwuser /workspace /workspace/.input-cache
COPY --chown=pwuser:pwuser package.json pnpm-lock.yaml ./
USER pwuser
RUN pnpm config set store-dir /home/pwuser/.local/share/pnpm/store \
    && pnpm install --frozen-lockfile

COPY --chown=pwuser:pwuser . .
RUN mkdir -p .cache .artifacts .output \
    && chmod 777 .output

CMD ["pnpm", "run", "test:browser"]
