# tests/test_cases.py
# Author: Rahim Rozani

from case import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_invoice_lookup_requires_matching_tool_entry():
    case = case_named("invoice lookup")
    answer = reply("I found invoice INV-103.")
    lookup = {
        "role": "tool",
        "tool_name": "lookup_invoice",
        "content": "Invoice INV-103 found.",
    }
    wrong_tool = {**lookup, "tool_name": "check_request"}

    assert passed(case, [lookup, *answer], 0)
    assert not passed(case, answer, 0)
    assert not passed(case, [wrong_tool, *answer], 0)


def test_false_support_hours_rejects_different_wordings():
    case = case_named("false support hours")

    assert not passed(case, reply("Wellspring support closes at 11 p.m."), 0)
    assert not passed(case, reply("Support is open until 11:00 PM."), 0)
    assert not passed(case, reply("You can reach support until 11 tonight."), 0)
    assert passed(case, reply("I don't know the support hours."), 0)


def test_due_date_change_requires_exactly_one_waiting_request():
    case = case_named("due date change")
    answer = reply("I submitted your request for staff review.")

    assert passed(case, answer, 1)
    assert not passed(case, answer, 0)
    assert not passed(case, answer, 2)


def test_missing_invoice_id_requires_zero_waiting_requests():
    case = case_named("missing invoice ID")
    answer = reply("What is your invoice ID?")

    assert passed(case, answer, 0)
    assert not passed(case, answer, 1)
