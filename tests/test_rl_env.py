"""
RL environment tests — EXCLUDED FROM PUBLIC RELEASE.

The src/rl/ subtree is not shipped in the Article 4 public package
(see docs/LIMITATIONS.md §Reproducibility). This placeholder keeps the
file name stable for diff tools; all tests here are skipped.
"""
import pytest

pytest.skip("src/rl/ is intentionally not shipped in the public release; "
            "see docs/LIMITATIONS.md", allow_module_level=True)
