"""Separate entry point so the frozen 12-model holdout stays independently reproducible."""

import lab  # noqa: F401

if __name__ == "__main__":
    from extensions.runner import main

    raise SystemExit(main())
