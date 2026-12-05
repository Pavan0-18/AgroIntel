"""Shared pytest configuration: keep the suite deterministic by disabling online lookups."""

import os

os.environ.setdefault("AGROINTEL_OFFLINE", "1")
