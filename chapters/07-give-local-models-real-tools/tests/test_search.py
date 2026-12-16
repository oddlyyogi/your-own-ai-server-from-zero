import index
import search


def test_search_finds_the_wifi_section(embedder, notes):
    chunks, vectors = index.build(embedder, index.MODEL, notes)
    question = "When does the guest wifi turn off?"
    hits = search.search(embedder, index.MODEL, chunks, vectors, question)
    score, best = hits[0]
    assert best["note"] == "a-wifi.md"
    assert "23:00" in best["text"]
    assert len(hits) == 3
    assert hits[0][0] >= hits[1][0] >= hits[2][0]


def test_qwen_question_gets_the_instruction(embedder, notes):
    model = "qwen3-embedding:0.6b"
    chunks, vectors = index.build(embedder, model, notes)
    search.search(embedder, model, chunks, vectors, "wifi?")
    query = embedder.calls[-1]["input"][0]
    assert query.startswith("Instruct: ")
    assert query.endswith("\nQuery:wifi?")


def test_nomic_question_gets_search_query(embedder, notes):
    model = "nomic-embed-text:v1.5"
    chunks, vectors = index.build(embedder, model, notes)
    search.search(embedder, model, chunks, vectors, "wifi?")
    assert embedder.calls[-1]["input"] == ["search_query: wifi?"]


def test_scores_are_cosines_between_minus_one_and_one(embedder, notes):
    model = "nomic-embed-text:v1.5"
    chunks, vectors = index.build(embedder, model, notes)
    hits = search.search(embedder, model, chunks, vectors, "lentil cumin")
    assert all(-1.0 <= score <= 1.0001 for score, _ in hits)
    assert hits[0][1]["note"] == "b-soup.md"


def test_main_prints_score_note_and_section(embedder, notes, monkeypatch,
                                            capsys):
    monkeypatch.chdir(notes.parent)
    monkeypatch.setattr(index.ollama, "Client", lambda: embedder)
    monkeypatch.setattr("sys.argv", ["index.py"])
    index.main()
    monkeypatch.setattr("sys.argv", ["search.py", "guest wifi", "-k", "1"])
    search.main()
    line = capsys.readouterr().out.strip().splitlines()[-1]
    assert line.endswith("a-wifi.md  ## Guest network")


def test_question_is_embedded_at_the_index_size(embedder, notes):
    chunks, vectors = index.build(embedder, index.MODEL, notes)
    search.search(embedder, index.MODEL, chunks, vectors, "wifi")
    assert embedder.calls[-1]["dimensions"] == vectors.shape[1]
