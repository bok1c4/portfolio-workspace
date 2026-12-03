// Package dataregister proves R-047 (no client or employer data): every data
// file and fixture under the watched folders of platform/ must be listed in a
// register that states it is synthetic and how it was made. An unlisted file,
// or a listed file that does not exist, fails the check.
package dataregister

import (
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

// Entry is one row of the data register.
type Entry struct {
	// Path is the file path relative to platform/, with forward slashes.
	Path string
	// Synthetic must be exactly "yes" for a valid entry.
	Synthetic string
	// HowMade describes how the file was produced. It must not be empty.
	HowMade string
}

// registerFileName is the name of the register itself, which is never
// required to list itself.
const registerFileName = "REGISTER.md"

// ParseRegister reads the Markdown table of a register. The header row and the
// separator row are skipped. Each other table row must have three cells:
// Path, Synthetic and How it was made. An error is returned for a row with an
// empty path, a Synthetic value other than "yes", or an empty "how made" cell.
func ParseRegister(markdown string) ([]Entry, error) {
	var entries []Entry
	for i, line := range strings.Split(markdown, "\n") {
		line = strings.TrimSpace(line)
		if !strings.HasPrefix(line, "|") {
			continue
		}
		cells := strings.Split(strings.Trim(line, "|"), "|")
		if len(cells) != 3 {
			return nil, fmt.Errorf("line %d: want 3 cells, got %d", i+1, len(cells))
		}
		first := strings.TrimSpace(cells[0])
		if first == "Path" || strings.HasPrefix(first, "---") {
			continue
		}
		e := Entry{
			Path:      strings.Trim(first, "` "),
			Synthetic: strings.TrimSpace(cells[1]),
			HowMade:   strings.TrimSpace(cells[2]),
		}
		if e.Path == "" {
			return nil, fmt.Errorf("line %d: empty path", i+1)
		}
		if e.Synthetic != "yes" {
			return nil, fmt.Errorf("line %d: %s: Synthetic must be exactly \"yes\", got %q", i+1, e.Path, e.Synthetic)
		}
		if e.HowMade == "" {
			return nil, fmt.Errorf("line %d: %s: empty \"how made\"", i+1, e.Path)
		}
		entries = append(entries, e)
	}
	return entries, nil
}

// Check compares the files on disk under each watched folder with the register
// entries. watched paths are relative to root. A watched folder that does not
// exist is skipped. It returns a sorted list of problem messages; an empty
// result means the check passed.
func Check(root string, watched []string, entries []Entry) []string {
	var problems []string

	registered := make(map[string]bool, len(entries))
	for _, e := range entries {
		registered[e.Path] = true
	}

	onDisk := make(map[string]bool)
	for _, w := range watched {
		dir := filepath.Join(root, filepath.FromSlash(w))
		info, err := os.Stat(dir)
		if err != nil || !info.IsDir() {
			continue
		}
		_ = filepath.WalkDir(dir, func(p string, d fs.DirEntry, err error) error {
			rel, relErr := filepath.Rel(root, p)
			if relErr != nil {
				rel = p
			}
			rel = filepath.ToSlash(rel)
			if err != nil {
				problems = append(problems, "cannot read: "+rel)
				if d != nil && d.IsDir() {
					return filepath.SkipDir
				}
				return nil
			}
			if d.IsDir() || !d.Type().IsRegular() {
				return nil
			}
			if d.Name() == registerFileName {
				return nil
			}
			onDisk[rel] = true
			return nil
		})
	}

	for p := range onDisk {
		if !registered[p] {
			problems = append(problems, "unregistered file: "+p)
		}
	}
	for p := range registered {
		info, err := os.Lstat(filepath.Join(root, filepath.FromSlash(p)))
		if err != nil || !info.Mode().IsRegular() {
			problems = append(problems, "registered file is missing: "+p)
		}
	}

	sort.Strings(problems)
	if len(problems) == 0 {
		return nil
	}
	return problems
}
