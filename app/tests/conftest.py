"""The kit's tests check server.py, console.py and the live check, NOT your orchestration.

They run against a copy of the kit's original demo desk (demo_desk.py), so they stay green after /go-live
replaces app/desk.py with your own logic. Put tests for YOUR logic in a new file, for example test_desk.py,
and import desk there directly.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import demo_desk  # noqa: E402
import server  # noqa: E402


@pytest.fixture(autouse=True)
def kit_demo_desk(monkeypatch):
    monkeypatch.setattr(server.desk, "run_once", demo_desk.run_once)
