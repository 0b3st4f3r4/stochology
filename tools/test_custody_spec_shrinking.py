#!/usr/bin/env python3
"""Regression tests for the custody spec-shrinking path gate.

`_has_path_spec_shrinking` must decide eligibility from the path before it
scans added lines. Otherwise any new Python tool that defines `main()` is
mistaken for spec shrinking, which is what happened to
`tools/verify_step3_routing.py` before this test existed.
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / ".agents" / "scripts" / "check_custody_provenance.py"


def load_module():
    spec = importlib.util.spec_from_file_location("custody_provenance_under_test", MODULE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class SpecShrinkingPathGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module()

    def test_new_tool_entrypoint_is_not_spec_shrinking(self):
        added = ["def main() -> int:", "    return 0", "", 'if __name__ == "__main__":', "    sys.exit(main())"]
        self.assertFalse(self.mod._has_path_spec_shrinking("tools/verify_step3_routing.py", added, added))

    def test_gate_script_entrypoint_still_counts(self):
        added = ["def main() -> int:", "    return 0"]
        self.assertTrue(self.mod._has_path_spec_shrinking(".agents/scripts/check_custody_provenance.py", added, added))

    def test_non_allowlisted_path_with_suspicious_line_is_ignored(self):
        added = ["fail-on-severity", "def main() -> int:"]
        self.assertFalse(self.mod._has_path_spec_shrinking("tools/anything.py", added, added))


if __name__ == "__main__":
    unittest.main()
