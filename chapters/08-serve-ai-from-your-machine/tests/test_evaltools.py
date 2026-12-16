import evaltools
from fakechat import ScriptedChat, call, reply


def run_case(case, *replies):
    client = ScriptedChat(*replies)
    answer, messages = evaltools.agent.run(
        client, case["question"], show=lambda s: None)
    return evaltools.check(case, messages, answer)


CASE = {"id": 4, "question": "Days from 2026-10-02 to 2026-12-08?",
        "tool": "days_between",
        "args": {"start": "2026-10-02", "end": "2026-12-08"},
        "expect": ["67"]}


def test_right_tool_right_args_right_answer():
    row = run_case(CASE,
                   reply("", call("days_between", start="2026-10-02",
                                  end="2026-12-08")),
                   reply("There are 67 days."))
    assert row["tool_ok"] and row["args_ok"] and row["answer_ok"]
    assert row["steps"] == 2
    assert row["errors"] == 0


def test_right_tool_wrong_args():
    row = run_case(CASE,
                   reply("", call("days_between", start="2026-10-02",
                                  end="2026-12-09")),
                   reply("68 days."))
    assert row["tool_ok"] and not row["args_ok"]
    assert not row["answer_ok"]


def test_no_tool_at_all():
    row = run_case(CASE, reply("About 66 days."))
    assert row["first"] == "none"
    assert not row["tool_ok"]


def test_errors_are_counted():
    row = run_case(CASE,
                   reply("", call("count_days", a="x")),
                   reply("I could not count them."))
    assert row["errors"] == 1
    assert not row["tool_ok"]


def test_cases_file_is_valid():
    cases = evaltools.score.load_cases(evaltools.CASES)
    names = {"none", "search_notes", "read_note", "list_notes",
             "days_between"}
    assert len(cases) == 17
    for case in cases:
        assert set(case["tool"].split("|")) <= names
