"""Allow running ``python -m campaign_plan_schema plans/*.json`` cleanly."""

import sys

from .validate import main

if __name__ == "__main__":
    sys.exit(main())
