// Command platformctl checks project descriptions and prints what the owner
// sets on the hosts by hand (ADR-0004). It never deploys anything: a deploy
// is stopped by a non-zero exit failing the CI check.
//
// Exit status: 0 success, 1 problems found, 2 usage error.
//
// Each sub-command lives in its own file and registers itself in an init
// function, so adding one means adding a file and nothing here.
package main

import (
	"fmt"
	"io"
	"os"
	"sort"
	"strings"
)

// Exit statuses.
const (
	exitOK       = 0
	exitProblems = 1
	exitUsage    = 2
)

// command runs one sub-command with the arguments after its name.
type command func(args []string, stdout, stderr io.Writer) int

var commands = map[string]command{}

// register adds a sub-command. The name may be two words, for example
// "railway plan".
func register(name string, c command) {
	if _, dup := commands[name]; dup {
		panic("platformctl: command registered twice: " + name)
	}
	commands[name] = c
}

// run dispatches args (without the program name) and returns the exit status.
func run(args []string, stdout, stderr io.Writer) int {
	if len(args) >= 2 {
		if c, ok := commands[args[0]+" "+args[1]]; ok {
			return c(args[2:], stdout, stderr)
		}
	}
	if len(args) >= 1 {
		if c, ok := commands[args[0]]; ok {
			return c(args[1:], stdout, stderr)
		}
	}
	if len(args) == 0 {
		fmt.Fprintln(stderr, "platformctl: no command given")
	} else {
		fmt.Fprintf(stderr, "platformctl: unknown command %q\n", strings.Join(args[:min(2, len(args))], " "))
	}
	usage(stderr)
	return exitUsage
}

func usage(w io.Writer) {
	var names []string
	for n := range commands {
		names = append(names, n)
	}
	sort.Strings(names)
	fmt.Fprintln(w, "usage: platformctl <command> [flags] [arguments]")
	fmt.Fprintln(w, "commands:")
	for _, n := range names {
		fmt.Fprintf(w, "  %s\n", n)
	}
}

func main() {
	os.Exit(run(os.Args[1:], os.Stdout, os.Stderr))
}
