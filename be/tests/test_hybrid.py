"""Hybrid search offline tests: switch off = the dense Retriever unchanged; switch on = one Qdrant query with a dense
and a sparse prefetch (same filter) fused by RRF on the hybrid collection. No Qdrant, no model."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from retrieval.hybrid import HYBRID_COLLECTION, HybridRetriever, sparse_vector


def point(cid):
    return Mock(id=cid, score=0.5, payload={"chunk_id": cid, "content": f"nội dung {cid}", "article": "Điều 35"})


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.embedder = Mock()
        self.embedder.encode.return_value = [[0.1, 0.2]]
        self.embedder.encode_sparse.return_value = ([[0.1, 0.2]], [{9: 0.2, 3: 0.4}])
        self.store = Mock(collection_name="legal_chunks")
        self.store.client.query_points.return_value = Mock(points=[point("a"), point("b")])
        self.retriever = HybridRetriever(self.embedder, self.store)

    def test_switch_off_is_the_dense_search(self):
        with patch.dict(os.environ, {"HYBRID_ENABLED": "0"}):
            out = self.retriever.search("báo trước 45 ngày", domain="lao_dong")
        kwargs = self.store.client.query_points.call_args.kwargs
        self.assertEqual(kwargs["collection_name"], "legal_chunks")
        self.assertEqual(kwargs["query"], [0.1, 0.2])
        self.embedder.encode_sparse.assert_not_called()
        self.assertEqual([r["chunk_id"] for r in out], ["a", "b"])

    def test_switch_on_fuses_dense_and_sparse_with_the_same_filter(self):
        from qdrant_client.models import Fusion
        with patch.dict(os.environ, {"HYBRID_ENABLED": "1"}):
            out = self.retriever.search("báo trước 45 ngày", domain="lao_dong")
        kwargs = self.store.client.query_points.call_args.kwargs
        self.assertEqual(kwargs["collection_name"], HYBRID_COLLECTION)
        self.assertEqual(kwargs["query"].fusion, Fusion.RRF)
        dense, sparse = kwargs["prefetch"]
        self.assertEqual((dense.using, sparse.using), ("dense", "sparse"))
        self.assertEqual(sparse.query.indices, [3, 9])                      # sorted token ids
        self.assertEqual(dense.filter, sparse.filter)
        self.assertIsNotNone(dense.filter)                                  # the domain filter reaches both lists
        self.embedder.encode_sparse.assert_called_once_with(["báo trước 45 ngày"], with_dense=True)  # one forward pass
        self.assertEqual(out[0]["metadata"]["article"], "Điều 35")

    def test_sparse_vector_and_empty_query(self):
        v = sparse_vector({7: 0.1, 2: 0.3})
        self.assertEqual((v.indices, v.values), ([2, 7], [0.3, 0.1]))
        with patch.dict(os.environ, {"HYBRID_ENABLED": "1"}):
            with self.assertRaises(ValueError):
                self.retriever.search("  ")


if __name__ == "__main__":
    unittest.main()
