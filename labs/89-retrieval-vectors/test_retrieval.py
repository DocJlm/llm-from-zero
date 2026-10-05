"""Check mathematical, encoding, permission and provenance invariants; do not require a desired semantic rank."""
import copy
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("_dense_test",HERE/"retrieval.py")
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class DenseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r.verify_inputs()
        cls.config,cls.profiles = r.read(HERE/"config.json"),r.read(HERE/"encoder-profiles.json")
        cls.expected = r.read(HERE/"expectations.json")
        cls.encoder = r.Encoder(cls.config,cls.profiles)
        cls.toy = r.ToyCorpus(r.read(HERE/"corpus.json"),r.read(HERE/"actors.json"))
        cls.retriever = r.Retriever(cls.toy,cls.encoder,cls.profiles["main"])

    def test_01_geometry_and_space_contract(self):
        g = r.read(HERE/"geometry.json")
        q = g["query"]
        for d in g["documents"]:
            self.assertEqual(math.fsum(a*b for a,b in zip(q,d["vector"])),g["hand_reference"]["raw_dot"][d["id"]])
            self.assertEqual(math.fsum((a-b)**2 for a,b in zip(q,d["vector"])),g["hand_reference"]["raw_l2_squared"][d["id"]])
        for name,profile in self.profiles.items():
            self.assertEqual(r.space_id(self.config,profile),self.expected["space_ids"][name])
        self.assertEqual(self.toy.index_id,self.expected["toy_index_id"])
        self.assertEqual(self.toy.policy_id,self.expected["toy_policy_id"])
        for actor in self.toy.actors["actors"]:
            self.assertEqual(self.retriever.view(actor)["view_id"],self.expected["toy_view_ids"][actor])

    def test_02_rejections_do_not_change_state(self):
        cases = r.read(HERE/"invalid-inputs.json")
        self.assertEqual(len(cases),40)
        for case in cases:
            with self.subTest(case=case["id"]):
                result = r.run_invalid(case,self.retriever)
                self.assertEqual(result["actual_error"],case["expected_error"])
                self.assertEqual(result["before_state"],result["after_state"])

    def test_03_tokenizer_boundaries(self):
        main = self.profiles["main"]
        cases = r.read(HERE/"tokenizer-cases.json")
        inputs = cases["texts"]+[{"id":x["id"],"role":x["role"],"text":x["repeat"]*x["count"]+x["suffix"]}
                                  for x in cases["generated_texts"]]
        observed = {x["id"]:self.encoder.prepare(x["text"],x["role"],main) for x in inputs}
        self.assertEqual(observed["real-wordpiece-suffix"]["encoding"]["input_ids"],self.expected["real_wordpiece_suffix_ids"])
        self.assertEqual(observed["only-nul"]["status"],"no_content_tokens")
        self.assertEqual(observed["empty"]["status"],"blank")
        self.assertEqual(observed["document-over-limit"]["full_token_count"],514)
        self.assertEqual(len(observed["document-over-limit"]["overflow"]),2)
        self.assertEqual(len(observed["query-over-limit"]["overflow"]),21)
        for trace in observed.values():
            for token in trace.get("token_rows",[]):
                lo,hi = token["offset"]
                self.assertEqual(trace["encoder_input"][lo:hi],token["slice"])
        literal = observed["literal-special"]
        index = next(x["position"] for x in literal["token_rows"] if x["token"]=="[PAD]")
        self.assertEqual(literal["encoding"]["attention_mask"][index],1)
        self.assertTrue(literal["token_rows"][index]["source_literal_special"])
        self.assertFalse(any(x["source_literal_special"] for x in observed["ascii-case"]["token_rows"]))

    def test_04_cpu_forward_batch_and_repeat(self):
        main = self.profiles["main"]
        docs = self.toy.snapshot["documents"]
        items = [(docs[i]["text"],"document") for i in [0,8,4]]+[("甲组的权重一共调了几轮？","query")]
        singles = self.encoder.encode_many(items,main,batch_size=1,use_cache=False)
        batched = self.encoder.encode_many(items,main,batch_size=4,use_cache=False)
        repeated = self.encoder.encode_many(items[:1],main,batch_size=1,use_cache=False)
        differences = []
        for a,b in zip(singles,batched):
            self.assertEqual(a["encoding_id"],b["encoding_id"])
            raw_diff = max(abs(x-y) for x,y in zip(a["raw_vector"],b["raw_vector"]))
            unit_diff = max(abs(x-y) for x,y in zip(a["unit_vector"],b["unit_vector"]))
            self.assertLessEqual(raw_diff,self.config["validation"]["batch_raw_atol"])
            self.assertLessEqual(unit_diff,self.config["validation"]["batch_unit_atol"])
            self.assertAlmostEqual(math.hypot(*b["unit_vector"]),1,delta=1e-5)
            differences.append({"raw_atol":raw_diff,"unit_atol":unit_diff})
        repeat_diff = max(abs(x-y) for x,y in zip(singles[0]["unit_vector"],repeated[0]["unit_vector"]))
        self.assertLessEqual(repeat_diff,1e-5)
        report = {"scope":"Actual CPU inference only; no quality gate or training", "items":items,
                  "single":singles,"batch":batched,"repeat":repeated,"differences":differences,
                  "repeat_unit_atol":repeat_diff,"loading_info":self.encoder.loading_info}
        if os.environ.get("LAB89_TEST_REPORT"):
            r.write(Path(os.environ["LAB89_TEST_REPORT"]),report)
        print("ACTUAL_BATCH_DIFFERENCES",json.dumps(differences),"REPEAT",repeat_diff)

    def test_05_permissions_empty_states_ties_and_scores(self):
        records = r.read(HERE/"requests.json")
        chosen = [c for c in records if c["id"] in {"learner-Q01","teacher-Q01","visitor-Q01","learner-Q09","learner-Q10","tiny-query-empty"}]
        outputs = {}
        for case in chosen:
            retriever = r.Retriever(self.toy,self.encoder,self.profiles[case["profile"]])
            outputs[case["id"]] = retriever.retrieve(case["request"])
        for key,status in self.expected["main_empty_statuses"].items():
            self.assertEqual(outputs[key]["status"],status)
        student,teacher = outputs["learner-Q01"],outputs["teacher-Q01"]
        self.assertEqual({x["doc_id"]:x["reason"] for x in student["excluded"]},self.expected["excluded_documents"])
        self.assertFalse({"T10","T11"}.intersection(x["doc_id"] for x in student["all_scores"]))
        all_teacher = {x["doc_id"]:x for x in teacher["all_scores"]}
        self.assertEqual(all_teacher["T01"]["encoding_id"],all_teacher["T10"]["encoding_id"])
        self.assertEqual(all_teacher["T01"]["score"],all_teacher["T10"]["score"])
        ids = [x["doc_id"] for x in teacher["all_scores"]]
        self.assertLess(ids.index("T01"),ids.index("T10"))
        bad = copy.deepcopy(records[0]["request"])
        bad["space_id"] = self.expected["space_ids"]["lowercase"]
        before = copy.deepcopy(self.encoder.stats)
        with self.assertRaises(r.Rejected) as context:
            self.retriever.retrieve(bad)
        self.assertEqual(context.exception.code,"stale_space")
        self.assertEqual(before,self.encoder.stats)

    def test_06_upstream_access_and_original_byte_locations(self):
        bindings = r.read(HERE/"lab87-inputs.json")
        for stage in ["S0","S1","S2","S3"]:
            corpus = r.Lab87Corpus(bindings,stage)
            pools = r.read(r.ROOT/f"labs/87-traceable-index/results/reference-v1/stages/{stage}/candidate-pools.json")
            for actor in ["learner","teacher","visitor"]:
                rows = corpus.candidates(actor)
                self.assertEqual(sorted(x["doc_id"] for x in rows),sorted(pools[actor]["chunk_ids"]))
            for row in corpus.candidates("teacher"):
                parts = corpus.locate(row,0,len(row["search_text"]))
                self.assertEqual("".join(p["text"] for p in parts),row["search_text"])
                for part in parts:
                    if part["kind"]=="synthetic_separator":
                        continue
                    entry = corpus.source_entries[r.identity(part["source"])]
                    raw = (r.ROOT/"labs/87-traceable-index/sources"/entry["path"]).read_bytes()
                    lo,hi = part["raw_bytes"]
                    self.assertEqual(raw[lo:hi].decode().replace("\r\n","\n").replace("\r","\n"),part["text"])
        r.verify_bindings(bindings["bindings"])

    def test_07_cli_and_existing_output(self):
        with tempfile.TemporaryDirectory(prefix="lab89-cli-") as folder:
            target = str(Path(folder)/"new")
            for args in [["--o",target],["--out",target,"--out",target],["--out",folder]]:
                result = subprocess.run([sys.executable,str(HERE/"retrieval.py"),*args],capture_output=True,text=True,timeout=15)
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(Path(target).exists())
            self.assertEqual(list(Path(folder).iterdir()),[])


if __name__ == "__main__":
    unittest.main()
