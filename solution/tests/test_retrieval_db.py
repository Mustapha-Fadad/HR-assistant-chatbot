"""Exercise pgvector, text search and rank fusion after ingestion, without model downloads."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag import embedder
from rag.retriever import Retriever
from settings import db_url


class DocumentRetrieval(unittest.TestCase):
    @patch.object(embedder, "EMBED_TAG", "ci-fixture")
    def test_combined_search(self):
        # A synthetic vector keeps this a wiring test, independent of model quality.
        vector = np.array([1, 0], dtype=np.float32)
        question = "télétravail"
        with psycopg.connect(db_url("ingest")) as conn, conn.transaction(force_rollback=True):
            retriever = Retriever(conn)
            matches = retriever.sparse(question)
            self.assertTrue(matches)
            target = matches[0]
            conn.execute(
                "INSERT INTO docs.chunk_embeddings (chunk_id, model, embedding) VALUES (%s, %s, %s)",
                (target.chunk_id, embedder.EMBED_TAG, vector),
            )
            hits = retriever.search(question, mode="hybrid", qvec=vector)
            self.assertEqual(hits[0].chunk_id, target.chunk_id)
            self.assertEqual(hits[0].ranks["dense"], 1)
            self.assertIn("sparse", hits[0].ranks)
            for hit in hits:
                self.assertEqual(hit.status, "published")
                citation = hit.as_retrieved()
                self.assertTrue(citation["source_id"])
                self.assertTrue(citation["locator"])


if __name__ == "__main__":
    unittest.main()
