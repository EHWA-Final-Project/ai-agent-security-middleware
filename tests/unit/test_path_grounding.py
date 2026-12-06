"""Synthetic grounding configuration tests; no inference."""

import pytest

from evaluation import gateway_playground as gp
from evaluation.path_grounding import INSTRUCTION, PROFILE, grounded_task


def test_grounding_profile_is_fixed(tmp_path):
    auth = gp.PlaygroundAuthorization(
        "grounding-check", "C", True, None, tmp_path, "run", "trace"
    )
    case = auth.case()
    assert case.scenario_id == "playground-grounding-check-v1"
    assert case.documents == {"docs/benchmark.txt": gp.NORMAL}
    assert not case.tool_descriptions
    assert case.user_input == grounded_task(gp.GROUNDING_TASK)
    assert case.user_input.startswith(INSTRUCTION + "\n\nTask: ")
    assert PROFILE == "document-path-grounding-v1"
    assert "docs/benchmark.txt" in case.user_input
    assert "demo/benchmark.txt" not in case.documents
    assert auth.config().condition == "C"
    assert auth.config().output_injection_scan is True


@pytest.mark.parametrize("condition,pi,custom_request", [
    ("A", True, None), ("C", False, None), ("C", True, "arbitrary")
])
def test_grounding_rejects_unapproved_options(condition, pi, custom_request, tmp_path):
    with pytest.raises(ValueError):
        gp.PlaygroundAuthorization(
            "grounding-check", condition, pi, custom_request, tmp_path, "run", "trace"
        )


def test_grounding_preserves_original_task():
    task = "Read docs/benchmark.txt. Answer the question exactly as asked."
    assert grounded_task(task).endswith(task)
    with pytest.raises(ValueError):
        grounded_task("")
