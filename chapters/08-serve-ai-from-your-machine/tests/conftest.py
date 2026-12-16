import zlib
from types import SimpleNamespace

import numpy as np
import pytest


class FakeEmbedder:
    """Stands in for ollama.Client().embed: a word-count vector, unit length.

    Texts that share words get close vectors, so search can be tested
    with no model at all.
    """

    def __init__(self, size=64):
        self.size = size
        self.calls = []

    def vector(self, text, dims=None):
        v = np.zeros(self.size)
        for word in text.lower().split():
            word = word.strip(".,:;?!()\"'")
            v[zlib.crc32(word.encode()) % self.size] += 1
        v = v[:dims]  # Matryoshka-style: keep the first dims numbers
        return (v / np.linalg.norm(v)).tolist()

    def embed(self, model, input, dimensions=None, **kwargs):
        call = {"model": model, "input": input, "dimensions": dimensions}
        self.calls.append(call)
        texts = [input] if isinstance(input, str) else input
        vectors = [self.vector(text, dimensions) for text in texts]
        return SimpleNamespace(embeddings=vectors)


@pytest.fixture
def embedder():
    return FakeEmbedder()


@pytest.fixture
def notes(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    (folder / "a-wifi.md").write_text(
        "# Router and wifi\n\nSet up on Monday.\n\n"
        "## Guest network\nThe guest wifi turns off at 23:00.\n\n"
        "## Printer\nThe printer sits on the shelf.\n"
    )
    (folder / "b-soup.md").write_text(
        "# Red lentil soup\n\n## Ingredients\nLentils, carrots, cumin.\n"
    )
    return folder
