#!/bin/sh
set -eu

THEME=${1:?theme is required}
SUB_URL=${2:-}
DOCKER=${DOCKER:-docker}
BROWSER_IMAGE=${BROWSER_IMAGE:-seasonal-forgetheme-browser:$(python3 tools/version.py --docker-tag 2>/dev/null || echo unversioned)}
ROOT=$(CDPATH=; cd -- "$(dirname -- "$0")/.." && pwd)
CACHE="$ROOT/.cache"
ARTIFACTS="$ROOT/.artifacts"
CONTAINER=""

mkdir -p "$CACHE" "$ARTIFACTS"
uid=$(id -u)
gid=$(id -g)
# Forgejo Docker jobs run as root, but Forgejo refuses to start as root.
# Use the official Playwright image's pwuser identity in that case.
if [ "$uid" -eq 0 ]; then
    uid=1001
    gid=1001
fi

trap 'if [ -n "$CONTAINER" ]; then "$DOCKER" rm "$CONTAINER" >/dev/null 2>&1 || :; fi' EXIT HUP INT TERM

CONTAINER=$(
    "$DOCKER" create --init --ipc=host --user "$uid:$gid" \
        --env "FORGEJO_TEST_THEME=$THEME" \
        --env "FORGEJO_SUB_URL=$SUB_URL" \
        --env FORGEJO_BINARY=/workspace/.input-cache/forgejo-15.0.15-linux-amd64 \
        --tmpfs "/workspace/.cache:uid=$uid,gid=$gid,mode=700" \
        --tmpfs "/workspace/.artifacts:uid=$uid,gid=$gid,mode=700" \
        "$BROWSER_IMAGE" sh -c '
            if [ -f /workspace/.input-cache/theme-catppuccin-mocha-maroon.css ]; then
                cp /workspace/.input-cache/theme-catppuccin-mocha-maroon.css /workspace/.cache/
            fi
            pnpm run test:browser
            status=$?
            cp -R /workspace/.artifacts/. /workspace/.output/ || :
            exit "$status"
        '
)

"$DOCKER" cp "$CACHE/theme-catppuccin-mocha-maroon.css" "$CONTAINER:/workspace/.input-cache/"
"$DOCKER" cp "$CACHE/forgejo-15.0.15-linux-amd64" "$CONTAINER:/workspace/.input-cache/"

status=0
"$DOCKER" start --attach "$CONTAINER" || status=$?
copy_status=0
"$DOCKER" cp "$CONTAINER:/workspace/.output/." "$ARTIFACTS/" || copy_status=$?

if [ "$status" -ne 0 ]; then
    printf '%s\n' 'Browser container artifacts:' >&2
    ls -la "$ARTIFACTS" >&2 || :
    if [ -f "$ARTIFACTS/forgejo.log" ]; then
        printf '%s\n' 'Forgejo fixture log:' >&2
        cat "$ARTIFACTS/forgejo.log" >&2
    fi
    printf '%s\n' 'Browser container log:' >&2
    "$DOCKER" logs "$CONTAINER" >&2 || :
    exit "$status"
fi
exit "$copy_status"
