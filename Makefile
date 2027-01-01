PNPM ?= pnpm
UV ?= uv
UV_CACHE_DIR ?= .cache/uv
DOCKER ?= docker
VERSION ?= $(shell python3 tools/version.py --docker-tag 2>/dev/null || echo unversioned)
REVISION ?= $(shell git rev-parse --verify HEAD 2>/dev/null || echo unknown)
BUILD_HOST_KERNEL ?= $(shell uname -sr 2>/dev/null | tr ' ' '_' || echo unknown)
BUILD_TOOLCHAIN ?= $(shell command -v go >/dev/null 2>&1 && go version 2>/dev/null | tr ' ' '_' || echo unknown)
BUILDHOST ?= $(shell hostname 2>/dev/null || echo unknown)
BUILT_AT ?= $(shell date -u +%Y-%m-%dT%H:%M:%SZ)
BROWSER_IMAGE ?= seasonal-forgetheme-browser:$(VERSION)

.PHONY: assets quality test test-browser test-browser-subpath browser-image browser-fixture package deploy-manifest deploy-image compatibility git-check version security

assets:
	$(UV) run --cache-dir "$(UV_CACHE_DIR)" --locked python tools/generate-assets.py

quality:
	$(PNPM) run quality
	test -z "$$(gofmt -l cmd/deploy-theme)"
	go test ./...
	$(UV) run --cache-dir "$(UV_CACHE_DIR)" --locked python tools/generate-assets.py --check

git-check:
	git diff --check

version:
	python3 tools/version.py check

# Requires the pinned gitleaks binary on PATH (CI installs 8.30.1).
security: version git-check
	gitleaks dir . --config .gitleaks.toml --redact --verbose --no-banner
	$(PNPM) run quality
	$(PNPM) test

test:
	$(PNPM) test

browser-image:
	$(DOCKER) build --file docker/browser.Dockerfile --tag $(BROWSER_IMAGE) .

browser-fixture:
	$(UV) run --cache-dir "$(UV_CACHE_DIR)" --locked python tools/prepare_browser_fixture.py

test-browser: browser-image browser-fixture
	DOCKER="$(DOCKER)" BROWSER_IMAGE="$(BROWSER_IMAGE)" sh tools/run-browser.sh seasonal-dark
	DOCKER="$(DOCKER)" BROWSER_IMAGE="$(BROWSER_IMAGE)" sh tools/run-browser.sh seasonal-light

test-browser-subpath: browser-image browser-fixture
	DOCKER="$(DOCKER)" BROWSER_IMAGE="$(BROWSER_IMAGE)" sh tools/run-browser.sh seasonal-dark /forge
	DOCKER="$(DOCKER)" BROWSER_IMAGE="$(BROWSER_IMAGE)" sh tools/run-browser.sh seasonal-light /forge

compatibility:
	$(PNPM) exec node tools/check-upstream.mjs

deploy-manifest:
	$(UV) run --cache-dir "$(UV_CACHE_DIR)" --locked python tools/deploy_manifest.py --output dist/deploy-manifest.json

deploy-image: deploy-manifest
	$(DOCKER) build --file docker/deploy.Dockerfile \
		--build-arg VERSION=$(VERSION) \
		--build-arg REVISION=$(REVISION) \
		--build-arg BUILD_HOST_KERNEL='$(BUILD_HOST_KERNEL)' \
		--build-arg BUILD_TOOLCHAIN='$(BUILD_TOOLCHAIN)' \
		--build-arg BUILDHOST='$(BUILDHOST)' \
		--build-arg BUILT_AT=$(BUILT_AT) \
		--tag seasonal-forgetheme-deploy:$(VERSION) .

package: quality test deploy-manifest
	$(UV) run --cache-dir "$(UV_CACHE_DIR)" --locked python tools/package.py
