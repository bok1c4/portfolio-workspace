"""The package installs and imports (design task T-01).

The tests that prove R-042 and R-113 can only run if this folder installs
as a package and imports: the gate's tests job installs it the way
scripts/test.sh does.
"""

import odoo_copilot


def test_r042_r113_the_package_imports_after_installing_this_folder():
    assert odoo_copilot.__name__ == "odoo_copilot"
