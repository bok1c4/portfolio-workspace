"""The package installs and imports (design task T-01).

R-025 needs a test command that can run at all: the tests job installs this
folder as a package and imports it. The eval harness will install it the
same way (C-005; evals design).
"""

import ask_boris


def test_r025_the_package_imports_after_installing_this_folder():
    assert ask_boris.__name__ == "ask_boris"
