"""Check contracts, source/access preservation and bounded real CPU reproducibility."""
import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("lab90", HERE/"retrieval.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


def save_optional_evidence(report):
    destination = os.environ.get("LLM0_LAB90_TEST_EVIDENCE")
    if destination:
        lab.write(Path(destination), report)


class RerankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pipeline = lab.Pipeline()
        cls.requests = {r["request_id"]:r for r in lab.read(HERE/"requests.json")}
        cls.expected = lab.read(HERE/"expectations.json")

    def test_01_frozen_inputs_and_all_main_saved_routes(self):
        self.assertEqual(len(self.pipeline.sources),26)
        self.assertEqual(len(self.requests),35)
        valid,empty = 0,0
        for source in self.pipeline.sources.values():
            if source["saved_status"] in {"empty_query","no_content_tokens"} or source["key"].endswith("Q11"):
                continue
            request = next(r for r in self.requests.values() if r["source_key"]==source["key"])
            corpus = self.pipeline.corpora["toy" if source["corpus"]=="toy" else "lab87-"+source["stage"]]
            view = self.pipeline.live_view(corpus,request["actor_id"],request)
            result = self.pipeline.dense_result(source,view,request)
            self.assertEqual(len(result["all_scores"]),source["all_scores_count"])
            valid += bool(result["all_scores"])
            empty += not result["all_scores"]
        self.assertEqual((valid,empty),(18,5))
        self.assertIsNone(self.pipeline.encoder.model)

    def test_02_invalid_inputs_do_not_change_state(self):
        rows = lab.read(HERE/"invalid-inputs.json")
        self.assertEqual(len(rows),47)
        for case in rows:
            with self.subTest(case=case["id"]):
                result = lab.run_invalid(case,self.pipeline)
                self.assertEqual(result["code"],case["expected"])
                self.assertEqual(result["before"],result["after"])
        self.assertIsNone(self.pipeline.encoder.model)

    def test_03_rank_arithmetic_and_empty_pair_boundary(self):
        hand = self.expected["hand_fusion"]
        result = lab.fuse(hand["routes"],hand["constant"])
        self.assertEqual([r["doc_id"] for r in result],hand["order"])
        self.assertEqual([r["fraction"] for r in result],hand["fractions"])
        self.assertEqual(lab.fuse({"lexical":[],"dense":[]},60),[])
        encoder = self.pipeline.encoder
        prepared = encoder.prepare("问题","原文<pad>。")
        literals = [t for t in prepared["tokens"] if t["id"]==1]
        self.assertEqual(len(literals),1)
        self.assertEqual(literals[0]["attention_mask"],1)
        self.assertFalse(literals[0]["template_special"])
        long = encoder.prepare("完成了吗？","甲"*520+"否")
        self.assertTrue(long["truncated"])
        self.assertEqual(long["query_tokens_removed"],0)
        self.assertNotIn("否",[t["raw_slice_at_native_offset"] for t in long["tokens"]])
        self.assertIsNone(encoder.model)

    def test_04_actual_cpu_batch_repeat(self):
        encoder = self.pipeline.encoder
        cases = lab.read(HERE/"pair-cases.json")[:3]
        inputs = [(r["query"],r["document"]) for r in cases]
        single = encoder.score_pairs(inputs,batch_size=1,use_cache=False)
        batch = encoder.score_pairs(inputs,batch_size=3,use_cache=False)
        repeated = encoder.score_pairs(inputs[:1],batch_size=1,use_cache=False)
        difference = max(abs(a["logit"]-b["logit"]) for a,b in zip(single,batch))
        repeat = abs(single[0]["logit"]-repeated[0]["logit"])
        self.assertLessEqual(difference,self.pipeline.config["validation"]["batch_logit_atol"])
        self.assertLessEqual(repeat,self.pipeline.config["validation"]["repeat_logit_atol"])
        self.assertEqual([r["pair_id"] for r in single],[r["pair_id"] for r in batch])
        self.assertFalse(encoder.model.training)
        report = {"scope":"Real fixed CPU logits only; no training or ranking quality gate.",
                  "single":single,"batch":batch,"repeated":repeated,
                  "batch_max_absolute_difference":difference,"repeat_absolute_difference":repeat,
                  "loading_info":encoder.loading_info}
        save_optional_evidence(report)

    def test_05_access_deep_pool_and_same_text(self):
        p = self.pipeline
        teacher = p.retrieve(self.requests["toy-teacher-Q01-deep"])
        learner = p.retrieve(self.requests["toy-learner-Q01-deep"])
        t = {r["doc_id"]:r for r in teacher["reranked"]}
        l = {r["doc_id"]:r for r in learner["reranked"]}
        self.assertEqual(len(t),12)
        self.assertEqual(len(l),10)
        self.assertIn("T10",t)
        self.assertNotIn("T10",l)
        self.assertNotIn("T11",l)
        self.assertEqual(t["T01"]["pair_id"],t["T10"]["pair_id"])
        self.assertEqual(t["T01"]["logit"],t["T10"]["logit"])
        for result in [teacher,learner]:
            allowed = {r["doc_id"] for r in result["common_view"]["candidates"]}
            pool = {r["doc_id"] for r in result["rerank_pool"]}
            self.assertLessEqual({r["doc_id"] for r in result["final"]},pool)
            self.assertLessEqual(pool,allowed)
            self.assertEqual(result["reranked"],sorted(result["reranked"],key=lambda r:(-r["logit"],r["doc_id"])))
        shallow = p.retrieve(self.requests["toy-learner-Q01-shallow"])
        self.assertLessEqual(len(shallow["rerank_pool"]),2)
        self.assertLessEqual({r["doc_id"] for r in shallow["final"]},{r["doc_id"] for r in shallow["rerank_pool"]})
        before = p.encoder.stats["scored_pairs"]
        visitor = p.retrieve(self.requests["toy-visitor-Q01-main"])
        self.assertEqual(visitor["status"],"no_candidates")
        self.assertEqual(visitor["final"],[])
        self.assertEqual(p.encoder.stats["scored_pairs"],before)

    def test_06_original_source_and_current_version(self):
        result = self.pipeline.retrieve(self.requests["lab87-S3-learner-main"])
        view = {r["doc_id"]:r for r in result["common_view"]["candidates"]}
        self.assertEqual(result["history"],{"stage":"S3","historical":False})
        for row in result["reranked"]:
            self.assertEqual("".join(p["text"] for p in row["source_parts"]),view[row["doc_id"]]["search_text"])
            self.assertEqual(row["source"],view[row["doc_id"]]["provenance"])
        request = copy.deepcopy(self.requests["lab87-S3-learner-main"])
        request["index_id"] = self.requests["lab87-S0-learner-main"]["index_id"]
        with self.assertRaises(lab.Rejected) as caught:
            self.pipeline.retrieve(request)
        self.assertEqual(caught.exception.code,"stale_index")

    def test_07_cli_refuses_ambiguous_or_existing_output(self):
        for args in [[],["--o","tmp"],["--out","a","--out","b"]]:
            with self.subTest(args=args),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as caught:
                lab.main(args)
            self.assertEqual(caught.exception.code,2)
        with tempfile.TemporaryDirectory(prefix="lab90-output-") as folder:
            with patch.object(lab,"Pipeline",side_effect=AssertionError("must reject before loading")),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as caught:
                lab.main(["--out",folder])
            self.assertEqual(caught.exception.code,1)


if __name__ == "__main__":
    unittest.main()
