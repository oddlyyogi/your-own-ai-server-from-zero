import json

import evalsearch
import index
import search

CASES = [
    {"id": 1, "kind": "plain", "note": "a-wifi.md",
     "question": "When does the guest wifi turn off?", "expect": ["23:00"]},
    {"id": 2, "kind": "plain", "note": "b-soup.md",
     "question": "Where does the printer sit?", "expect": ["cumin"]},
    {"id": 3, "kind": "not-in-note", "note": "b-soup.md",
     "question": "Lentil soup price?", "expect": ["don't know"]},
]
MODEL = "nomic-embed-text:v1.5"


def test_check_finds_the_answer_in_the_top_chunks(embedder, notes,
                                                  monkeypatch):
    monkeypatch.chdir(notes.parent)
    chunks, vectors = index.build(embedder, MODEL)
    first, found, hits = evalsearch.check(embedder, MODEL, chunks, vectors,
                                          CASES[0])
    assert first is True
    assert found is True
    assert len(hits) == 3


def test_evaluate_counts_and_skips_not_in_note(embedder, notes,
                                               monkeypatch, capsys):
    monkeypatch.chdir(notes.parent)
    firsts, founds = evalsearch.evaluate(embedder, MODEL, CASES)
    out = capsys.readouterr().out
    assert (firsts, founds) == (2, 1)
    assert "q2 missed, top chunk:" in out
    assert "a-wifi.md  ## Printer" in out
    assert "q3" not in out
    assert "right note first 2/3, answer in top 3 1/2" in out


def test_dims_flag_reaches_ollama(embedder, notes, monkeypatch, capsys):
    monkeypatch.chdir(notes.parent)
    evalsearch.evaluate(embedder, MODEL, CASES[:1], dims=16)
    assert embedder.calls[0]["dimensions"] == 16
    assert embedder.calls[-1]["dimensions"] == 16
    assert "dims 16:" in capsys.readouterr().out


def test_no_prefix_empties_both_tables(embedder, notes, monkeypatch,
                                       capsys):
    monkeypatch.chdir(notes.parent)
    monkeypatch.setattr(index, "DOC_PREFIX", dict(index.DOC_PREFIX))
    monkeypatch.setattr(search, "QUERY_PREFIX", dict(search.QUERY_PREFIX))
    lines = [json.dumps(c) for c in CASES[:1]]
    (notes.parent / "evalset.jsonl").write_text("\n".join(lines) + "\n")
    monkeypatch.setattr(evalsearch.ollama, "Client", lambda: embedder)
    monkeypatch.setattr("sys.argv", ["evalsearch.py", "--no-prefix"])
    evalsearch.main()
    assert not embedder.calls[0]["input"][0].startswith("search_")
    assert embedder.calls[-1]["input"] == [CASES[0]["question"]]
    assert "answer in top 3 1/1" in capsys.readouterr().out
