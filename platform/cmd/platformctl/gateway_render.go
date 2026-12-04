package main

import (
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"

	"github.com/bok1c4/portfolio-workspace/platform/internal/description"
	"github.com/bok1c4/portfolio-workspace/platform/internal/gatewayconfig"
)

func init() { register("gateway render", runGatewayRender) }

// runGatewayRender implements `platformctl gateway render WHAT ENV`: it
// prints, from config/models.yaml, what the `cloudflare-*` jobs apply to one
// environment (T-16; R-017, R-018, R-019, R-043, R-046, R-055):
//
//	route    the dynamic route, as the body of Cloudflare's create call
//	limits   the body of the count store Worker's `limits` call
//	gateway  the gateway's name and the settings it must read back as
//
// The output depends on the file alone (same file, same bytes). A file with
// any problem prints the problems and renders nothing (status 1).
func runGatewayRender(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("gateway render", flag.ContinueOnError)
	fs.SetOutput(stderr)
	fs.Usage = func() {
		fmt.Fprintln(stderr, "usage: platformctl gateway render [--root DIR] [--config FILE] route|limits|gateway dev|prod")
		fs.PrintDefaults()
	}
	var root, config string
	fs.StringVar(&root, "root", "", "repository root (default: the folder holding .git, found upwards from the working directory)")
	fs.StringVar(&config, "config", "", "model configuration (default: "+gatewayconfig.RelPath+" under the root)")
	pos, status, ok := parseInterleaved(fs, args)
	if !ok {
		return status
	}
	if len(pos) != 2 {
		fs.Usage()
		return exitUsage
	}
	what, env := pos[0], pos[1]
	if what != "route" && what != "limits" && what != "gateway" {
		fmt.Fprintf(stderr, "platformctl gateway render: unknown output %q (route, limits or gateway)\n", what)
		return exitUsage
	}
	if env != "dev" && env != "prod" {
		fmt.Fprintf(stderr, "platformctl gateway render: unknown environment %q (dev or prod)\n", env)
		return exitUsage
	}
	if config == "" {
		if root == "" {
			wd, err := os.Getwd()
			if err != nil {
				fmt.Fprintln(stderr, "platformctl gateway render:", err)
				return exitUsage
			}
			if root, err = description.FindRoot(wd); err != nil {
				fmt.Fprintln(stderr, "platformctl gateway render:", err)
				return exitUsage
			}
		}
		config = filepath.Join(root, filepath.FromSlash(gatewayconfig.RelPath))
	}
	c, err := gatewayconfig.Load(config)
	if err != nil {
		fmt.Fprintf(stderr, "platformctl gateway render: %s: %v\n", config, err)
		return exitProblems
	}
	if ps := gatewayconfig.Check(c); len(ps) > 0 {
		for _, p := range ps {
			fmt.Fprintf(stderr, "%s: %s\n", config, p)
		}
		return exitProblems
	}
	var out []byte
	switch what {
	case "route":
		out, err = gatewayconfig.RenderRoute(c)
	case "limits":
		out, err = gatewayconfig.RenderLimits(c, env)
	case "gateway":
		out, err = gatewayconfig.RenderGateway(c, env)
	}
	if err != nil {
		fmt.Fprintln(stderr, "platformctl gateway render:", err)
		return exitProblems
	}
	_, _ = stdout.Write(out)
	return exitOK
}
