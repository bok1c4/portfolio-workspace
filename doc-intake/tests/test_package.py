"""The package installs and imports (design task T-01).

The tests that prove R-057 and R-065 can only run if this folder installs
as a package and imports: the gate's tests job installs it the way
scripts/test.sh does, and the eval harness will install it from this
folder (C-005, rule C005-10).
"""

import doc_intake


def test_r057_r065_the_package_imports_after_installing_this_folder():
    assert doc_intake.__name__ == "doc_intake"
