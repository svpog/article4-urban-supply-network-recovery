"""Skipped in public release.

This test depended on experimental series removed from the public package
(D-, R-, S-, M4, M5ceiling or on the private Article 1 artefact tree).
Scientific coverage of the shipped FAIR + U1 code paths is provided by
the other tests in this suite; see docs/LIMITATIONS.md §Reproducibility.
"""
import pytest
pytest.skip("Not part of public release — depends on removed experimental "
            "series / private artefact tree; see docs/LIMITATIONS.md",
            allow_module_level=True)
