import unittest

from ingestion import DocumentIngestor


class _Row:
    def __init__(self, embedding, index):
        self.embedding = embedding
        self.index = index


class _EmbeddingsResponse:
    def __init__(self, data):
        self.data = data


class _EmbeddingsClient:
    def __init__(self):
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        batch = kwargs["input"]
        return _EmbeddingsResponse([
            _Row([float(i)], i) for i in range(len(batch))
        ])


class _Client:
    def __init__(self):
        self.embeddings = _EmbeddingsClient()


class IngestionBatchingTests(unittest.TestCase):
    def test_embed_texts_uses_batch_input(self):
        ingestor = DocumentIngestor.__new__(DocumentIngestor)
        ingestor.client = _Client()
        ingestor.embed_model = "embed-model"
        ingestor.timeout_seconds = 10
        ingestor.embed_batch_size = 16

        vectors = ingestor._embed_texts(["a", "b", "c"])

        self.assertEqual(len(vectors), 3)
        self.assertEqual(len(ingestor.client.embeddings.calls), 1)
        self.assertEqual(ingestor.client.embeddings.calls[0]["input"], ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
