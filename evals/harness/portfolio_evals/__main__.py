"""`python -m portfolio_evals`: the one command (R-001)."""

import sys

from portfolio_evals.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
