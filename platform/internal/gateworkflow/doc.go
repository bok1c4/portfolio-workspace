// Package gateworkflow holds only tests: they read
// .github/workflows/gate.yml and check the rules its header lists, so that
// no job that can run on a pull request is given a key, and the deploy
// jobs run only on main, behind their switches and their checks (R-004,
// R-006, R-040; design, "Deploy", "Public repository"; ADR-0005).
package gateworkflow
