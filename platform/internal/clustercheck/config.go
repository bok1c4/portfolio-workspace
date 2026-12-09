package clustercheck

import (
	"bytes"
	"fmt"
	"os"

	"gopkg.in/yaml.v3"
)

// ConfigRelPath is cluster.yaml's place, relative to the repository root.
const ConfigRelPath = "platform/cluster/cluster.yaml"

// Config is cluster.yaml.
type Config struct {
	Capacity struct {
		MemoryLimitTotal string `yaml:"memory_limit_total"`
		DiskTotal        string `yaml:"disk_total"`
		SystemAllowance  string `yaml:"system_allowance"`
	} `yaml:"capacity"`
	PublicAddresses []Address `yaml:"public_addresses"`
	Images          []Image   `yaml:"images"`
}

// Address is one name the tunnel publishes and the service it leads to.
type Address struct {
	Host    string `yaml:"host"`
	Service string `yaml:"service"`
}

// Image is one image the workspace builds for the cluster.
type Image struct {
	Name       string   `yaml:"name"`
	Repository string   `yaml:"repository"`
	Context    string   `yaml:"context"`
	Dockerfile string   `yaml:"dockerfile"`
	Sources    []string `yaml:"sources"`
	Test       string   `yaml:"test"`
}

// LoadConfig reads and checks cluster.yaml.
func LoadConfig(path string) (*Config, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var c Config
	dec := yaml.NewDecoder(bytes.NewReader(raw))
	dec.KnownFields(true)
	if err := dec.Decode(&c); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	for _, q := range []struct{ name, v string }{
		{"memory_limit_total", c.Capacity.MemoryLimitTotal},
		{"disk_total", c.Capacity.DiskTotal},
		{"system_allowance", c.Capacity.SystemAllowance},
	} {
		if _, err := ParseBytes(q.v); err != nil {
			return nil, fmt.Errorf("%s: capacity.%s: %w", path, q.name, err)
		}
	}
	seen := map[string]bool{}
	for _, img := range c.Images {
		if img.Name == "" || img.Repository == "" || img.Context == "" || img.Dockerfile == "" || len(img.Sources) == 0 || img.Test == "" {
			return nil, fmt.Errorf("%s: an image needs a name, a repository, a context, a Dockerfile, its sources and a test", path)
		}
		if seen[img.Name] {
			return nil, fmt.Errorf("%s: image %q is listed twice", path, img.Name)
		}
		seen[img.Name] = true
	}
	return &c, nil
}
