"""Unit tests for Action."""

from bond_async import Action


def test_action_eq():
    """Tests that different Action instances compare correctly."""
    assert Action("name-1", argument="arg-1") == Action("name-1", argument="arg-1")
    assert Action("name-1", argument="arg-1") != Action("name-other", argument="arg-1")
    assert Action("name-1", argument="arg-1") != Action("name-1", argument="arg-other")
    assert Action("name-1", argument="arg-1") != Action(
        "name-other", argument="arg-other"
    )


def test_action_not_equal_to_other_types():
    """Tests that an Action compares unequal to objects that are not Actions."""
    assert Action("name-1") != "name-1"
    assert Action("name-1") != None  # noqa: E711
