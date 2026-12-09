package addressscan

import (
	"strings"
	"testing"
)

func TestR082PrivateAddressesAreFound(t *testing.T) {
	for _, s := range []string{
		"host: 10.0.0.5", "server 172.16.0.1:6443", "172.31.255.254", "ssh user@192.168.1.20",
		"x=169.254.1.1;", "addr fd12:3456:789a::1", "fe80::1%eth0", "[fc00::1]:80",
	} {
		if !Line(s) {
			t.Errorf("not found in %q", s)
		}
	}
}

func TestR082PublicAndOtherNumbersPass(t *testing.T) {
	for _, s := range []string{
		"1.1.1.1", "172.15.0.1", "172.32.0.1", "8.8.8.8", "version 1.10.2.3", "v110.0.0.1",
		"2001:db8::1", "image: x:v3.6.4", "sha256:fd12ab", "price 192.1680",
		"10.0.0.5 " + Marker,
	} {
		if Line(s) {
			t.Errorf("found in %q", s)
		}
	}
}

func TestR082TestFilesAreSkipped(t *testing.T) {
	for _, f := range []string{"a/b_test.go", "lib/python/tests/x.py", "pkg/testdata/in.txt", "test_filters.py", "x_test.py", "s/deploy_test.sh"} {
		if !Skipped(f) {
			t.Errorf("%s not skipped", f)
		}
	}
	for _, f := range []string{"platform/cluster/cluster.yaml", "docs/testing.md", "contest/a.go"} {
		if Skipped(f) {
			t.Errorf("%s skipped", f)
		}
	}
}

const diff = `diff --git a/platform/notes.md b/platform/notes.md
--- a/platform/notes.md
+++ b/platform/notes.md
@@ -3,0 +4,2 @@ intro
+the server is at 192.168.1.20
+nothing here
@@ -10 +12 @@
-old 10.0.0.1
+new 10.0.0.2 ` + Marker + `
diff --git a/platform/x_test.go b/platform/x_test.go
--- a/platform/x_test.go
+++ b/platform/x_test.go
@@ -1,0 +1 @@
+const a = "10.1.2.3"
diff --git a/gone.txt b/gone.txt
--- a/gone.txt
+++ /dev/null
@@ -1 +0,0 @@
-10.9.9.9
`

func TestR082DiffReportsFileAndLineOnly(t *testing.T) {
	got, err := Diff(strings.NewReader(diff))
	if err != nil {
		t.Fatal(err)
	}
	if len(got) != 1 || got[0] != (Finding{"platform/notes.md", 4}) {
		t.Fatalf("got %v", got)
	}
	if strings.Contains(got[0].String(), "192.168") {
		t.Fatal("the finding repeats the address")
	}
}
