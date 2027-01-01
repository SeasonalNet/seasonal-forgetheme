package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

func TestInstallReinstallUpgradeAndUninstall(t *testing.T) {
	root := t.TempDir()
	payload := filepath.Join(root, "payload")
	target := filepath.Join(root, "target")
	state := filepath.Join(root, "state")
	writeTestPayload(t, payload, "one.css", "one", "1.0.0", "rev-one")
	opts := options{payload: payload, target: target, state: state}
	manifest, err := loadManifest(payload)
	if err != nil {
		t.Fatal(err)
	}
	if err := validatePayload(payload, manifest); err != nil {
		t.Fatal(err)
	}
	if err := install(opts, manifest); err != nil {
		t.Fatal(err)
	}
	if err := verify(opts, manifest); err != nil {
		t.Fatal(err)
	}
	if err := install(opts, manifest); err != nil {
		t.Fatal(err)
	}

	writeTestPayload(t, payload, "two.css", "two", "2.0.0", "rev-two")
	manifest, err = loadManifest(payload)
	if err != nil {
		t.Fatal(err)
	}
	if err := validatePayload(payload, manifest); err != nil {
		t.Fatal(err)
	}
	if err := install(opts, manifest); err != nil {
		t.Fatal(err)
	}
	if _, err := os.Stat(filepath.Join(target, "public", "assets", "css", "one.css")); !os.IsNotExist(err) {
		t.Fatalf("obsolete file still exists or stat failed: %v", err)
	}
	if data, err := os.ReadFile(filepath.Join(target, "public", "assets", "css", "two.css")); err != nil || string(data) != "two" {
		t.Fatalf("upgraded file mismatch: %q, %v", data, err)
	}
	if err := uninstall(opts); err != nil {
		t.Fatal(err)
	}
	if _, err := os.Stat(filepath.Join(target, "public", "assets", "css", "two.css")); !os.IsNotExist(err) {
		t.Fatalf("uninstall did not remove managed file: %v", err)
	}
}

func TestInstallRejectsUnmanagedCollision(t *testing.T) {
	root := t.TempDir()
	payload := filepath.Join(root, "payload")
	target := filepath.Join(root, "target")
	state := filepath.Join(root, "state")
	writeTestPayload(t, payload, "collision.css", "payload", "1.0.0", "rev")
	path := filepath.Join(target, "public", "assets", "css", "collision.css")
	if err := os.MkdirAll(filepath.Dir(path), 0755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(path, []byte("operator-owned"), 0644); err != nil {
		t.Fatal(err)
	}
	manifest, err := loadManifest(payload)
	if err != nil {
		t.Fatal(err)
	}
	if err := install(options{payload: payload, target: target, state: state}, manifest); err == nil {
		t.Fatal("expected unmanaged collision")
	}
	data, _ := os.ReadFile(path)
	if string(data) != "operator-owned" {
		t.Fatal("collision changed operator-owned file")
	}
}

func writeTestPayload(t *testing.T, payload, name, contents, version, revision string) {
	t.Helper()
	path := filepath.Join(payload, "public", "assets", "css", name)
	if err := os.MkdirAll(filepath.Dir(path), 0755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(path, []byte(contents), 0644); err != nil {
		t.Fatal(err)
	}
	digest := sha256.Sum256([]byte(contents))
	manifest := Manifest{
		Schema: 1, Version: version, Revision: revision,
		ForgejoCompatibility: []string{"15.0.15"},
		Files:                []ManifestFile{{Path: "public/assets/css/" + name, SHA256: hex.EncodeToString(digest[:]), Size: int64(len(contents)), Mode: "0644"}},
	}
	data, err := json.Marshal(manifest)
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(payload, "manifest.json"), data, 0644); err != nil {
		t.Fatal(err)
	}
}
