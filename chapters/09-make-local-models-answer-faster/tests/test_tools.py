import tools


def test_every_tool_has_a_function_and_a_closed_schema():
    for t in tools.TOOLS:
        name = t["function"]["name"]
        assert name in tools.FUNCTIONS
        params = t["function"]["parameters"]
        assert params["additionalProperties"] is False


def test_no_tool_writes_runs_commands_or_uses_the_network():
    names = set(tools.FUNCTIONS)
    assert names == {"search_notes", "read_note", "list_notes",
                     "days_between"}
    source = open("tools.py").read()
    for word in ("write_text", "subprocess", "os.system", "urlopen",
                 "requests", "open(", "unlink"):
        assert word not in source


def test_days_between():
    result = tools.run_tool(None, "days_between",
                            {"start": "2026-10-02", "end": "2026-12-08"})
    assert result == "67 days"


def test_impossible_date_comes_back_as_an_error():
    result = tools.run_tool(None, "days_between",
                            {"start": "2026-02-30", "end": "2026-03-01"})
    assert result.startswith("Error:")


def test_unknown_tool():
    result = tools.run_tool(None, "delete_note", {"name": "x.md"})
    assert result == "Error: there is no tool named delete_note."


def test_missing_argument_is_rejected_before_running():
    result = tools.run_tool(None, "list_notes", {})
    assert result.startswith("Error: bad arguments for list_notes")
    assert "'month' is a required property" in result


def test_extra_argument_is_rejected():
    result = tools.run_tool(None, "list_notes",
                            {"month": "2026-03", "year": "2026"})
    assert "Additional properties" in result


def test_bad_month_format_is_rejected():
    result = tools.run_tool(None, "list_notes", {"month": "March 2026"})
    assert "does not match" in result


def test_path_outside_notes_is_rejected(notes, monkeypatch):
    monkeypatch.setattr(tools, "NOTES", notes)
    result = tools.run_tool(None, "read_note", {"name": "../ask.py"})
    assert result.startswith("Error: bad arguments for read_note")


def test_read_note_and_invented_name(notes, monkeypatch):
    monkeypatch.setattr(tools, "NOTES", notes)
    text = tools.run_tool(None, "read_note", {"name": "b-soup.md"})
    assert text.startswith("# Red lentil soup")
    made_up = tools.run_tool(None, "read_note", {"name": "soup.md"})
    assert made_up.startswith("Error: no note named soup.md")


def test_list_notes_by_month(tmp_path, monkeypatch):
    (tmp_path / "2026-03-04-dentist.md").write_text("# Dentist")
    (tmp_path / "2026-04-08-library.md").write_text("# Library")
    monkeypatch.setattr(tools, "NOTES", tmp_path)
    assert tools.list_notes(None, "2026-03") == "2026-03-04-dentist.md"
    assert tools.list_notes(None, "2026-09") == "No notes from 2026-09."


def test_search_notes_names_each_note(embedder, monkeypatch):
    chunks = [{"note": "a-wifi.md", "text": "Router\nguest wifi 23:00"},
              {"note": "b-soup.md", "text": "Soup\nlentils"}]
    vectors = __import__("numpy").array(
        [embedder.vector(c["text"]) for c in chunks], dtype="float32")
    monkeypatch.setattr(tools.search, "load",
                        lambda: ("m", chunks, vectors))
    result = tools.run_tool(embedder, "search_notes",
                            {"query": "guest wifi"})
    assert result.startswith("From a-wifi.md:")
