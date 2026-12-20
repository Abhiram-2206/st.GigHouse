"""Unit tests for dynamic ₹500 earning milestone calculation."""

from app.services.mediator import compute_dynamic_milestone


def test_dynamic_milestone_table():
    cases = [
        (0, 500, 0.0, 500, 0),
        (250, 500, 50.0, 250, 0),
        (500, 1000, 50.0, 500, 500),
        (750, 1000, 75.0, 250, 500),
        (1000, 1500, 66.67, 500, 1000),
        (1350, 1500, 90.0, 150, 1000),
        (1500, 2000, 75.0, 500, 1500),
        (2750, 3000, 91.67, 250, 2500),
    ]
    for paid, expected_next, expected_pct, expected_rem, expected_prev in cases:
        res = compute_dynamic_milestone(paid, step=500)
        assert res["next_milestone_inr"] == expected_next, f"paid={paid}: {res}"
        assert res["milestone_progress_pct"] == expected_pct, f"paid={paid}: {res}"
        assert res["remaining_to_milestone_inr"] == expected_rem, f"paid={paid}: {res}"
        assert res["previous_milestone_inr"] == expected_prev, f"paid={paid}: {res}"
        assert res["next_milestone_inr"] > paid
