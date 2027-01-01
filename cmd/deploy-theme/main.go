package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"syscall"
	"time"
)

var (
	buildHostKernel = "unknown"
	buildToolchain  = "unknown"
	buildHost       = "unknown"
	buildVersion    = "unknown"
	buildRevision   = "unknown"
	buildTime       = "unknown"
)

const (
	manifestSchema = 1
	receiptName    = "seasonal-forgetheme-receipt.json"
	journalName    = "seasonal-forgetheme-pending.json"
)

type Manifest struct {
	Schema               int            `json:"schema"`
	Version              string         `json:"version"`
	Revision             string         `json:"revision"`
	ForgejoCompatibility []string       `json:"forgejo_compatibility"`
	Files                []ManifestFile `json:"files"`
}

type ManifestFile struct {
	Path   string `json:"path"`
	SHA256 string `json:"sha256"`
	Size   int64  `json:"size"`
	Mode   string `json:"mode"`
}

type Receipt struct {
	Schema               int            `json:"schema"`
	Version              string         `json:"version"`
	Revision             string         `json:"revision"`
	ForgejoCompatibility []string       `json:"forgejo_compatibility"`
	Files                []ManifestFile `json:"files"`
}

type options struct {
	payload string
	target  string
	state   string
	dryRun  bool
}

type ownedFile struct {
	path   string
	sha256 string
	mode   os.FileMode
}

func main() {
	command, opts, err := parseArgs(os.Args[1:])
	if err != nil {
		fatal(err)
	}
	if command == "version" {
		if _, err := fmt.Fprintf(os.Stdout, "seasonal-forgetheme deploy-theme installer schema 1\nversion=%s\nrevision=%s\nbuild-time=%s\nbuild-host=%s\nbuild-host-kernel=%s\nbuild-toolchain=%s\n", buildVersion, buildRevision, buildTime, buildHost, buildHostKernel, buildToolchain); err != nil {
			fatal(err)
		}
		return
	}
	if err := run(command, opts); err != nil {
		fatal(err)
	}
}

func parseArgs(args []string) (string, options, error) {
	command := "install"
	if len(args) > 0 && !strings.HasPrefix(args[0], "-") {
		command, args = args[0], args[1:]
	}
	if command != "install" && command != "verify" && command != "uninstall" && command != "version" {
		return "", options{}, fmt.Errorf("unknown command %q", command)
	}
	fs := flag.NewFlagSet(command, flag.ContinueOnError)
	fs.SetOutput(io.Discard)
	opts := options{}
	fs.StringVar(&opts.payload, "payload", "/payload", "packaged payload root")
	fs.StringVar(&opts.target, "target", "/target", "Forgejo CustomPath subset")
	fs.StringVar(&opts.state, "state", "/state", "installer state directory")
	fs.BoolVar(&opts.dryRun, "dry-run", false, "show the plan without changing files")
	if err := fs.Parse(args); err != nil {
		return "", options{}, err
	}
	if command == "version" {
		return command, opts, nil
	}
	if fs.NArg() != 0 {
		return "", options{}, fmt.Errorf("unexpected arguments: %s", strings.Join(fs.Args(), " "))
	}
	if command != "install" && opts.dryRun {
		return "", options{}, errors.New("--dry-run is only valid with install")
	}
	return command, opts, nil
}

func run(command string, opts options) error {
	manifest, err := loadManifest(opts.payload)
	if err != nil {
		return err
	}
	if err := validatePayload(opts.payload, manifest); err != nil {
		return err
	}
	if command == "verify" {
		return verify(opts, manifest)
	}
	if command == "uninstall" {
		return uninstall(opts)
	}
	return install(opts, manifest)
}

func loadManifest(payload string) (Manifest, error) {
	data, err := os.ReadFile(filepath.Join(payload, "manifest.json"))
	if err != nil {
		return Manifest{}, fmt.Errorf("read manifest: %w", err)
	}
	var manifest Manifest
	if err := json.Unmarshal(data, &manifest); err != nil {
		return Manifest{}, fmt.Errorf("parse manifest: %w", err)
	}
	if manifest.Schema != manifestSchema || manifest.Version == "" || manifest.Revision == "" {
		return Manifest{}, errors.New("manifest has unsupported schema or missing release metadata")
	}
	if len(manifest.Files) == 0 {
		return Manifest{}, errors.New("manifest contains no managed files")
	}
	return manifest, nil
}

func validatePayload(payload string, manifest Manifest) error {
	seen := make(map[string]bool, len(manifest.Files))
	for _, file := range manifest.Files {
		if !validManagedPath(file.Path) || seen[file.Path] {
			return fmt.Errorf("manifest contains invalid or duplicate path %q", file.Path)
		}
		seen[file.Path] = true
		if len(file.SHA256) != sha256.Size*2 {
			return fmt.Errorf("manifest has invalid hash for %q", file.Path)
		}
		if _, err := hex.DecodeString(file.SHA256); err != nil {
			return fmt.Errorf("manifest has invalid hash for %q", file.Path)
		}
		path, err := safeJoin(payload, file.Path)
		if err != nil {
			return err
		}
		info, err := os.Lstat(path)
		if err != nil {
			return fmt.Errorf("payload file %q: %w", file.Path, err)
		}
		if !info.Mode().IsRegular() {
			return fmt.Errorf("payload file %q is not regular", file.Path)
		}
		if info.Size() != file.Size {
			return fmt.Errorf("payload size mismatch for %q", file.Path)
		}
		digest, err := fileHash(path)
		if err != nil {
			return fmt.Errorf("hash payload file %q: %w", file.Path, err)
		}
		if digest != file.SHA256 {
			return fmt.Errorf("payload checksum mismatch for %q", file.Path)
		}
	}
	return nil
}

func install(opts options, manifest Manifest) error {
	if opts.dryRun {
		plan, err := buildPlan(opts, manifest, nil)
		if err != nil {
			return err
		}
		printPlan(plan)
		return nil
	}
	unlock, err := acquireLock(opts.state)
	if err != nil {
		return err
	}
	defer unlock()
	if _, err := os.Stat(filepath.Join(opts.state, journalName)); err == nil {
		return errors.New("a previous install has pending recovery state; inspect the journal before retrying")
	} else if !os.IsNotExist(err) {
		return fmt.Errorf("inspect pending recovery state: %w", err)
	}
	previous, err := readReceipt(opts.state)
	if err != nil {
		return err
	}
	plan, err := buildPlan(opts, manifest, previous)
	if err != nil {
		return err
	}
	if err := os.MkdirAll(opts.state, 0755); err != nil {
		return fmt.Errorf("create state directory: %w", err)
	}
	if err := writeJSONAtomic(filepath.Join(opts.state, journalName), plan); err != nil {
		return fmt.Errorf("write recovery journal: %w", err)
	}
	if err := applyPlan(opts, plan); err != nil {
		return err
	}
	receipt := Receipt{Schema: manifest.Schema, Version: manifest.Version, Revision: manifest.Revision, ForgejoCompatibility: manifest.ForgejoCompatibility, Files: manifest.Files}
	if err := writeJSONAtomic(filepath.Join(opts.state, receiptName), receipt); err != nil {
		return fmt.Errorf("commit receipt: %w", err)
	}
	_ = os.Remove(filepath.Join(opts.state, journalName))
	fmt.Printf("installed %s (%d managed files)\n", manifest.Version, len(manifest.Files))
	return nil
}

type plan struct {
	CreateOrReplace []ManifestFile `json:"create_or_replace"`
	Remove          []ownedFile    `json:"remove"`
}

func buildPlan(opts options, manifest Manifest, previous *Receipt) (plan, error) {
	var result plan
	old := map[string]ManifestFile{}
	if previous != nil {
		if previous.Schema != manifestSchema {
			return plan{}, errors.New("existing receipt has unsupported schema")
		}
		for _, file := range previous.Files {
			if !validManagedPath(file.Path) || old[file.Path].Path != "" {
				return plan{}, errors.New("existing receipt has invalid or duplicate ownership")
			}
			old[file.Path] = file
		}
	}
	for _, file := range manifest.Files {
		path, err := safeJoin(opts.target, file.Path)
		if err != nil {
			return plan{}, err
		}
		if err := ensureNoSymlinkParents(opts.target, path); err != nil {
			return plan{}, err
		}
		info, err := os.Lstat(path)
		if os.IsNotExist(err) {
			continue
		}
		if err != nil {
			return plan{}, fmt.Errorf("inspect target %q: %w", file.Path, err)
		}
		if info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
			return plan{}, fmt.Errorf("target collision at %q", file.Path)
		}
		prior, owned := old[file.Path]
		if !owned {
			return plan{}, fmt.Errorf("unmanaged target collision at %q", file.Path)
		}
		digest, err := fileHash(path)
		if err != nil {
			return plan{}, fmt.Errorf("hash target %q: %w", file.Path, err)
		}
		if digest != prior.SHA256 {
			return plan{}, fmt.Errorf("managed target %q has drifted; reconcile it before installing", file.Path)
		}
	}
	for path, prior := range old {
		if _, stillManaged := findManifest(manifest.Files, path); stillManaged {
			continue
		}
		target, err := safeJoin(opts.target, path)
		if err != nil {
			return plan{}, err
		}
		info, err := os.Lstat(target)
		if os.IsNotExist(err) {
			continue
		}
		if err != nil || info.IsDir() || info.Mode()&os.ModeSymlink != 0 {
			return plan{}, fmt.Errorf("obsolete managed path %q is not a regular file", path)
		}
		digest, err := fileHash(target)
		if err != nil || digest != prior.SHA256 {
			return plan{}, fmt.Errorf("obsolete managed target %q has drifted; refusing removal", path)
		}
		mode := info.Mode().Perm()
		result.Remove = append(result.Remove, ownedFile{path: path, sha256: prior.SHA256, mode: mode})
	}
	result.CreateOrReplace = append(result.CreateOrReplace, manifest.Files...)
	sort.Slice(result.Remove, func(i, j int) bool { return result.Remove[i].path < result.Remove[j].path })
	return result, nil
}

func applyPlan(opts options, p plan) error {
	for _, file := range p.CreateOrReplace {
		source, _ := safeJoin(opts.payload, file.Path)
		destination, _ := safeJoin(opts.target, file.Path)
		if err := os.MkdirAll(filepath.Dir(destination), 0755); err != nil {
			return fmt.Errorf("create directory for %q: %w", file.Path, err)
		}
		if err := replaceFile(source, destination, file.Mode); err != nil {
			return fmt.Errorf("install %q: %w", file.Path, err)
		}
	}
	for _, file := range p.Remove {
		destination, _ := safeJoin(opts.target, file.path)
		if err := os.Remove(destination); err != nil && !os.IsNotExist(err) {
			return fmt.Errorf("remove obsolete %q: %w", file.path, err)
		}
	}
	return nil
}

func verify(opts options, manifest Manifest) error {
	receipt, err := readReceipt(opts.state)
	if err != nil {
		return err
	}
	if receipt.Version != manifest.Version || !sameFiles(receipt.Files, manifest.Files) {
		return errors.New("installation receipt does not match payload manifest")
	}
	for _, file := range receipt.Files {
		path, _ := safeJoin(opts.target, file.Path)
		info, err := os.Lstat(path)
		if err != nil || !info.Mode().IsRegular() {
			return fmt.Errorf("managed file %q is missing or not regular", file.Path)
		}
		digest, err := fileHash(path)
		if err != nil || digest != file.SHA256 {
			return fmt.Errorf("managed file %q has drifted", file.Path)
		}
	}
	fmt.Printf("verified %s (%d managed files)\n", receipt.Version, len(receipt.Files))
	return nil
}

func uninstall(opts options) error {
	unlock, err := acquireLock(opts.state)
	if err != nil {
		return err
	}
	defer unlock()
	receipt, err := readReceipt(opts.state)
	if err != nil {
		return err
	}
	for _, file := range receipt.Files {
		path, _ := safeJoin(opts.target, file.Path)
		info, err := os.Lstat(path)
		if os.IsNotExist(err) {
			continue
		}
		if err != nil || !info.Mode().IsRegular() {
			return fmt.Errorf("refusing to uninstall %q: not a regular file", file.Path)
		}
		digest, err := fileHash(path)
		if err != nil || digest != file.SHA256 {
			return fmt.Errorf("refusing to uninstall drifted file %q", file.Path)
		}
	}
	for _, file := range receipt.Files {
		path, _ := safeJoin(opts.target, file.Path)
		if err := os.Remove(path); err != nil && !os.IsNotExist(err) {
			return fmt.Errorf("remove %q: %w", file.Path, err)
		}
	}
	if err := os.Remove(filepath.Join(opts.state, receiptName)); err != nil && !os.IsNotExist(err) {
		return fmt.Errorf("remove receipt: %w", err)
	}
	fmt.Printf("uninstalled %s\n", receipt.Version)
	return nil
}

func readReceipt(state string) (*Receipt, error) {
	data, err := os.ReadFile(filepath.Join(state, receiptName))
	if os.IsNotExist(err) {
		return nil, nil
	}
	if err != nil {
		return nil, fmt.Errorf("read receipt: %w", err)
	}
	var receipt Receipt
	if err := json.Unmarshal(data, &receipt); err != nil || receipt.Schema != manifestSchema {
		return nil, errors.New("receipt is malformed or has unsupported schema")
	}
	return &receipt, nil
}

func acquireLock(state string) (func(), error) {
	if err := os.MkdirAll(state, 0755); err != nil {
		return nil, fmt.Errorf("create state directory: %w", err)
	}
	path := filepath.Join(state, ".lock")
	file, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		if errors.Is(err, syscall.EEXIST) {
			return nil, errors.New("another installer is running (state lock exists)")
		}
		return nil, fmt.Errorf("acquire state lock: %w", err)
	}
	_, _ = fmt.Fprintf(file, "%d %s\n", os.Getpid(), time.Now().UTC().Format(time.RFC3339))
	_ = file.Close()
	return func() { _ = os.Remove(path) }, nil
}

func replaceFile(source, destination, mode string) error {
	parsed, err := parseMode(mode)
	if err != nil {
		return err
	}
	input, err := os.Open(source)
	if err != nil {
		return err
	}
	defer input.Close()
	temporary, err := os.CreateTemp(filepath.Dir(destination), ".seasonal-forgetheme-*")
	if err != nil {
		return err
	}
	temporaryName := temporary.Name()
	defer os.Remove(temporaryName)
	if err := temporary.Chmod(parsed); err != nil {
		_ = temporary.Close()
		return err
	}
	if _, err := io.Copy(temporary, input); err != nil {
		_ = temporary.Close()
		return err
	}
	if err := temporary.Sync(); err != nil {
		_ = temporary.Close()
		return err
	}
	if err := temporary.Close(); err != nil {
		return err
	}
	return os.Rename(temporaryName, destination)
}

func writeJSONAtomic(path string, value any) error {
	data, err := json.MarshalIndent(value, "", "  ")
	if err != nil {
		return err
	}
	data = append(data, '\n')
	file, err := os.CreateTemp(filepath.Dir(path), ".seasonal-forgetheme-state-*")
	if err != nil {
		return err
	}
	name := file.Name()
	defer os.Remove(name)
	if err := file.Chmod(0644); err != nil {
		_ = file.Close()
		return err
	}
	if _, err := file.Write(data); err != nil {
		_ = file.Close()
		return err
	}
	if err := file.Sync(); err != nil {
		_ = file.Close()
		return err
	}
	if err := file.Close(); err != nil {
		return err
	}
	return os.Rename(name, path)
}

func safeJoin(root, relative string) (string, error) {
	if !validManagedPath(relative) && relative != "manifest.json" {
		return "", fmt.Errorf("invalid relative path %q", relative)
	}
	cleanRoot, err := filepath.Abs(root)
	if err != nil {
		return "", err
	}
	joined := filepath.Join(cleanRoot, filepath.FromSlash(relative))
	clean, err := filepath.Abs(joined)
	if err != nil || (clean != cleanRoot && !strings.HasPrefix(clean, cleanRoot+string(os.PathSeparator))) {
		return "", fmt.Errorf("path escapes root: %q", relative)
	}
	return clean, nil
}

func ensureNoSymlinkParents(root, path string) error {
	root, _ = filepath.Abs(root)
	current := root
	relative, _ := filepath.Rel(root, path)
	for _, part := range strings.Split(relative, string(os.PathSeparator))[:max(0, len(strings.Split(relative, string(os.PathSeparator)))-1)] {
		current = filepath.Join(current, part)
		info, err := os.Lstat(current)
		if os.IsNotExist(err) {
			return nil
		}
		if err != nil {
			return err
		}
		if info.Mode()&os.ModeSymlink != 0 || !info.IsDir() {
			return fmt.Errorf("target parent is unsafe: %s", current)
		}
	}
	return nil
}

func validManagedPath(path string) bool {
	return (strings.HasPrefix(path, "public/") || strings.HasPrefix(path, "templates/")) &&
		!filepath.IsAbs(path) && filepath.Clean(filepath.FromSlash(path)) == filepath.FromSlash(path) &&
		!strings.Contains(path, "\\") && !strings.HasSuffix(path, "/")
}

func fileHash(path string) (string, error) {
	file, err := os.Open(path)
	if err != nil {
		return "", err
	}
	defer file.Close()
	hash := sha256.New()
	if _, err := io.Copy(hash, file); err != nil {
		return "", err
	}
	return hex.EncodeToString(hash.Sum(nil)), nil
}

func parseMode(value string) (os.FileMode, error) {
	var mode uint32
	if _, err := fmt.Sscanf(value, "%o", &mode); err != nil || mode&0777 == 0 {
		return 0, fmt.Errorf("invalid file mode %q", value)
	}
	return os.FileMode(mode & 0777), nil
}

func findManifest(files []ManifestFile, path string) (ManifestFile, bool) {
	for _, file := range files {
		if file.Path == path {
			return file, true
		}
	}
	return ManifestFile{}, false
}

func sameFiles(a, b []ManifestFile) bool {
	if len(a) != len(b) {
		return false
	}
	for index := range a {
		if a[index] != b[index] {
			return false
		}
	}
	return true
}

func printPlan(value plan) {
	for _, file := range value.CreateOrReplace {
		fmt.Printf("install %s\n", file.Path)
	}
	for _, file := range value.Remove {
		fmt.Printf("remove %s\n", file.path)
	}
}

func fatal(err error) {
	fmt.Fprintln(os.Stderr, "deploy-theme:", err)
	os.Exit(1)
}

func max(a, b int) int {
	if a > b {
		return a
	}
	return b
}
