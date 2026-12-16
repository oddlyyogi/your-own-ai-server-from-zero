import json

import numpy as np

import index


def test_split_note_gives_one_chunk_per_section(notes):
    chunks = index.split_note(notes / "a-wifi.md")
    assert len(chunks) == 3
    assert [c["note"] for c in chunks] == ["a-wifi.md"] * 3
    assert chunks[1]["text"].startswith("Router and wifi\n## Guest network")


def test_every_chunk_starts_with_the_note_title(notes):
    for chunk in index.split_note(notes / "a-wifi.md"):
        assert chunk["text"].splitlines()[0] == "Router and wifi"


def test_build_embeds_every_chunk_once(embedder, notes):
    chunks, vectors = index.build(embedder, index.MODEL, notes)
    assert len(chunks) == 4
    assert vectors.shape == (4, embedder.size)
    assert vectors.dtype == np.float32
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0)


def test_the_default_model_is_nomic():
    assert index.MODEL == "nomic-embed-text:v1.5"


def test_nomic_documents_get_their_prefix(embedder, notes):
    index.build(embedder, "nomic-embed-text:v1.5", notes)
    sent = embedder.calls[0]["input"]
    assert all(t.startswith("search_document: ") for t in sent)


def test_qwen_documents_get_no_instruction(embedder, notes):
    index.build(embedder, "qwen3-embedding:0.6b", notes)
    sent = embedder.calls[0]["input"]
    assert sent[0].startswith("Router and wifi")


def test_main_writes_vectors_and_chunks(embedder, notes, monkeypatch):
    monkeypatch.chdir(notes.parent)
    monkeypatch.setattr(index.ollama, "Client", lambda: embedder)
    monkeypatch.setattr("sys.argv", ["index.py"])
    index.main()
    saved = json.loads((notes.parent / "chunks.json").read_text())
    assert saved["model"] == index.MODEL
    assert len(saved["chunks"]) == 4
    assert np.load(notes.parent / "vectors.npy").shape == (4, 64)


def test_dims_is_passed_to_ollama(embedder, notes):
    index.build(embedder, index.MODEL, notes, dims=256)
    assert embedder.calls[0]["dimensions"] == 256
