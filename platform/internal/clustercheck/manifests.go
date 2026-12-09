package clustercheck

import (
	"errors"
	"fmt"
	"io"

	"gopkg.in/yaml.v3"
)

// Object is one rendered manifest, with where it came from.
type Object struct {
	Source string // the folder it was rendered from
	Kind   string
	Name   string
	Body   map[string]any
}

// ParseManifests reads a stream of YAML documents, as `kubectl kustomize`
// prints them. Empty documents are skipped; a document with no kind is an
// error.
func ParseManifests(source string, r io.Reader) ([]Object, error) {
	dec := yaml.NewDecoder(r)
	var out []Object
	for {
		var body map[string]any
		err := dec.Decode(&body)
		if errors.Is(err, io.EOF) {
			return out, nil
		}
		if err != nil {
			return nil, fmt.Errorf("%s: %w", source, err)
		}
		if body == nil {
			continue
		}
		kind, _ := body["kind"].(string)
		if kind == "" {
			return nil, fmt.Errorf("%s: a document has no kind", source)
		}
		name, _ := dig(body, "metadata", "name").(string)
		out = append(out, Object{Source: source, Kind: kind, Name: name, Body: body})
	}
}

// dig follows map keys and returns nil when one is missing.
func dig(v any, keys ...string) any {
	for _, k := range keys {
		m, ok := v.(map[string]any)
		if !ok {
			return nil
		}
		v = m[k]
	}
	return v
}

func list(v any) []any {
	l, _ := v.([]any)
	return l
}

func str(v any) string {
	s, _ := v.(string)
	return s
}
