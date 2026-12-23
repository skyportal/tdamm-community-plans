"""Allow running ``python -m tdamm_community_plans plans/*.json`` cleanly."""

import sys

from .validate import main

if __name__ == "__main__":
    sys.exit(main())
