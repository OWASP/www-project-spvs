"""Contract tests every check function in CHECK_REGISTRY must satisfy.

The checks each have their own behavioral tests. These assert the shape of
what they return, which nothing previously did -- and that gap mattered:
build_report used to count an unrecognized status into a brand-new summary
bucket, so a single typo ("skiped") produced a miscounted report that
looked entirely correct. report.py now rejects those, and this suite makes
sure no registered check can produce one in the first place.
"""

from __future__ import annotations

import inspect

import pytest

from spvs_check.controls import CHECK_REGISTRY, CONTROL_METADATA
from spvs_check.report import VALID_CONFIDENCE, VALID_STATUSES


class _AlwaysEmptyClient:
    """Answers every request with the least informative valid response.

    Every check should handle this without raising -- it stands in for a
    token that can see nothing and a repo with no configuration at all.
    """

    def get(self, path, params=None):
        return 404, None

    def get_all_pages(self, path, params=None):
        return []


def _ctx():
    return {"owner": "acme", "repo": "widgets", "org": None, "default_branch": "main", "prompt_path": None}


@pytest.mark.parametrize("req_id", sorted(CHECK_REGISTRY))
def test_check_returns_the_documented_shape(req_id):
    outcome = CHECK_REGISTRY[req_id](_AlwaysEmptyClient(), _ctx())

    assert isinstance(outcome, dict), f"{req_id} returned {type(outcome).__name__}, not a dict"
    assert outcome["status"] in VALID_STATUSES, f"{req_id} returned status {outcome['status']!r}"
    assert outcome["confidence"] in VALID_CONFIDENCE, f"{req_id} returned confidence {outcome['confidence']!r}"
    assert isinstance(outcome["evidence"], str) and outcome["evidence"].strip(), (
        f"{req_id} returned empty evidence; every result needs a human-readable reason"
    )


@pytest.mark.parametrize("req_id", sorted(CHECK_REGISTRY))
def test_check_survives_a_client_that_knows_nothing(req_id):
    """A check must degrade to a result, never raise -- cli.py's broad except is a backstop, not the plan."""
    CHECK_REGISTRY[req_id](_AlwaysEmptyClient(), _ctx())


@pytest.mark.parametrize("req_id", sorted(CHECK_REGISTRY))
def test_check_is_registered_against_a_real_control(req_id):
    assert req_id in CONTROL_METADATA


@pytest.mark.parametrize("req_id", sorted(CHECK_REGISTRY))
def test_check_has_a_docstring_naming_its_control(req_id):
    """Each check's docstring is where the mapping from code to standard lives."""
    doc = inspect.getdoc(CHECK_REGISTRY[req_id]) or ""
    assert doc.startswith(req_id), f"{req_id}'s docstring should start with its req_id, got: {doc[:40]!r}"
