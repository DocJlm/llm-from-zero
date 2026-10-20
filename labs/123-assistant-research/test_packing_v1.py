"""Contract checks for expensive group admission, byte budgets and current heads."""
import unittest
from common_v1 import current_documents
from packing_v1 import select_units


def chunk(index, text="x", doc="Page"):
    return dict(evidence_id=f"{doc}:r1:c{index}", doc_id=doc, revision=1,
                chunk_index=index, text=text)


def hit(piece, rank=1):
    return {"rank": rank, "evidence": piece}


class PackingTests(unittest.TestCase):
    def test_expansion_is_indivisible_and_does_not_skip_a_later_small_hit(self):
        chunks = [chunk(0, "甲"), chunk(1, "乙"), chunk(2, "丙"), chunk(0, "z", "Other")]
        result = select_units([hit(chunks[1]), hit(chunks[3], 2)], chunks, "adjacent",
                              dict(max_items=8, max_text_utf8=8))
        self.assertEqual(result["evidence"], [])
        self.assertEqual([d["status"] for d in result["decisions"]],
                         ["budget_exceeded", "after_budget_cut"])

    def test_deduplication_before_budget(self):
        chunks = [chunk(i) for i in range(4)]
        result = select_units([hit(chunks[1]), hit(chunks[2], 2)], chunks, "adjacent",
                              dict(max_items=4, max_text_utf8=4))
        self.assertEqual([c["chunk_index"] for c in result["evidence"]], [0, 1, 2, 3])
        self.assertEqual(result["decisions"][1]["fresh_text_utf8"], 1)

    def test_bytes_are_utf8_not_codepoints(self):
        chunks = [chunk(0, "甲"), chunk(1, "b")]
        result = select_units([hit(chunks[0]), hit(chunks[1], 2)], chunks, "atomic",
                              dict(max_items=8, max_text_utf8=3))
        self.assertEqual(result["usage"], dict(items=1, text_utf8=3))

    def test_expansion_never_crosses_document_or_revision(self):
        chunks = [chunk(0), chunk(1), chunk(0, "OTHER", "Other"),
                  dict(chunk(2, "OLD"), revision=2, evidence_id="Page:r2:c2")]
        result = select_units([hit(chunks[1])], chunks, "adjacent",
                              dict(max_items=8, max_text_utf8=1200))
        self.assertEqual([c["text"] for c in result["evidence"]], ["x", "x"])

    def test_item_limit_is_distinct_from_byte_limit(self):
        chunks = [chunk(i) for i in range(3)]
        result = select_units([hit(chunks[1])], chunks, "adjacent",
                              dict(max_items=2, max_text_utf8=1200))
        self.assertEqual(result["decisions"][0]["limits"], ["max_items"])

    def test_current_heads_never_fall_back_to_stale_revision(self):
        docs = [dict(doc_id="A", revision=1), dict(doc_id="A", revision=2)]
        self.assertEqual(current_documents(docs, {"A": 2}), [docs[1]])
        with self.assertRaisesRegex(ValueError, "missing current"):
            current_documents(docs, {"A": 3})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            current_documents(docs + [docs[1]], {"A": 2})


if __name__ == "__main__":
    unittest.main()
