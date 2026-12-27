from unittest import TestCase
from unittest.mock import patch

from app.ai.embeddings import embed_documents, embed_query


@patch("app.ai.embeddings.get_embeddings")
class EmbeddingTests(TestCase):
    def test_query_returns_one_vector(self, get_embeddings):
        client = get_embeddings.return_value
        client.embed_query.return_value = [0.1, 0.2]
        self.assertEqual(embed_query("question"), [0.1, 0.2])
        client.embed_query.assert_called_once_with("question")

    def test_documents_passed_as_one_batch(self, get_embeddings):
        client = get_embeddings.return_value
        client.embed_documents.return_value = [[0.1], [0.2]]
        self.assertEqual(embed_documents(["a", "b"]), [[0.1], [0.2]])
        client.embed_documents.assert_called_once_with(["a", "b"])
