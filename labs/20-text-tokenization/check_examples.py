"""Actual arithmetic and behavior checks; no model tokenizer benchmarks."""

import codecs
from collections import Counter
import copy
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unicodedata
import unittest

import text_tokenization as lab

RECORDS = json.loads((lab.HERE / "corpus.json").read_text(encoding="utf-8"))


def priority_oracle(text, merges):
    """Independent encoding: replace only the earliest-rank eligible occurrence."""
    ids = list(text.encode("utf-8"))
    ranks = {tuple(pair): rank for rank, pair in enumerate(merges)}
    while True:
        eligible = [(ranks[tuple(ids[i:i+2])], i) for i in range(len(ids)-1)
                    if tuple(ids[i:i+2]) in ranks]
        if not eligible:
            return ids
        rank, i = min(eligible)
        ids = ids[:i] + [257+rank] + ids[i+2:]


class TokenizationChecks(unittest.TestCase):
    def test_utf8_exact_units(self):
        self.assertEqual("我学AI🙂".encode("utf-8").hex(), "e68891e5ada64149f09f9982")
        self.assertEqual((len("我学AI🙂"), len("我学AI🙂".encode("utf-8"))), (5,12))
        self.assertEqual((len("e\u0301"), len("e\u0301".encode("utf-8"))), (2,3))

    def test_manual_grapheme_examples_are_labeled_not_an_algorithm(self):
        examples = {r["name"]:r for r in lab.unicode_examples()}
        self.assertEqual(examples["zwj_emoji"]["codepoint_count"],3)
        self.assertEqual(examples["zwj_emoji"]["byte_count"],11)
        for row in examples.values():
            self.assertEqual("".join(row["manual_grapheme_segments"]),row["text"])
            self.assertIn("not computed segmentation",row["grapheme_basis"])
        # Counts here are manually reviewed fixtures, not proof of arbitrary segmentation.
        self.assertEqual([examples[n]["manual_grapheme_count"] for n in
                          ["precomposed","combining","zwj_emoji","flag","crlf","empty"]],
                         [1,1,1,1,1,0])

    def test_normalization_collisions_and_compatibility_boundary(self):
        self.assertNotEqual("é","e\u0301")
        self.assertEqual(unicodedata.normalize("NFC","e\u0301"),"é")
        self.assertEqual(unicodedata.normalize("NFC","x²"),"x²")
        self.assertEqual(unicodedata.normalize("NFKC","x²"),"x2")
        self.assertEqual(unicodedata.normalize("NFKC","ＡＩ"),"AI")
        self.assertEqual(unicodedata.normalize("NFKC","A\nB"),"A\nB")

    def test_strict_truncation_and_incremental_completion(self):
        raw="我学AI".encode("utf-8")
        with self.assertRaises(UnicodeDecodeError):
            raw[:2].decode("utf-8")
        self.assertEqual(raw[:2].decode("utf-8","replace"),"\ufffd")
        decoder=codecs.getincrementaldecoder("utf-8")()
        self.assertEqual(decoder.decode(raw[:2],False),"")
        self.assertEqual(decoder.decode(raw[2:5],False),"我")
        self.assertEqual(decoder.decode(raw[5:],True),"学AI")
        decoder=codecs.getincrementaldecoder("utf-8")()
        with self.assertRaises(UnicodeDecodeError):
            decoder.decode(raw[:2],True)

    def test_two_hand_computed_rounds(self):
        model,h=lab.train_records(RECORDS)
        self.assertEqual(model.merges,[(65,73),(257,32)])
        self.assertEqual([r["pair_frequency"] for r in h],[4,2])
        self.assertEqual([r["replacements"] for r in h],[4,2])
        self.assertEqual([sum(map(len,h[0]["before"])),sum(map(len,h[0]["after"])),
                          sum(map(len,h[1]["after"]))],[17,13,11])
        self.assertEqual(h[1]["after"],[[258,257],[258,65],[230,136,145,229,173,166,257]])
        self.assertEqual(len(model.vocab)+1,259)

    def test_count_ties_ignore_record_order(self):
        self.assertEqual(lab.train(["abac"],1)[0].merges,[(97,98)])
        self.assertEqual(lab.train(["baba"],1)[0].merges,[(98,97)])
        a=lab.train(["bc","ab","我学AI"],7)[0].to_dict()
        b=lab.train(["我学AI","ab","bc"],7)[0].to_dict()
        self.assertEqual(a,b)

    def test_overlapping_count_is_not_replacements(self):
        model,h=lab.train(["aaaa"],1)
        self.assertEqual(h[0]["pair_frequency"],3)
        self.assertEqual(h[0]["replacements"],2)
        self.assertEqual(model.encode("aaaa"),[257,257])
        self.assertEqual(model.decode([257,257]),"aaaa")

    def test_no_pair_crosses_document_boundary(self):
        model,h=lab.train(["a","b"],2)
        self.assertEqual(model.merges,[])
        self.assertEqual(h,[])
        self.assertEqual(lab.train(["ab"],1)[0].merges,[(97,98)])

    def test_validation_and_test_changes_cannot_train_merges(self):
        altered=copy.deepcopy(RECORDS)
        for record in altered:
            if record["split"]!="train":
                record["text"]="zz"*200
        a=lab.train_records(RECORDS,10)[0].to_dict()
        b=lab.train_records(altered,10)[0].to_dict()
        self.assertEqual(a,b)
        # This counterexample confirms that accidentally including the holdout would matter.
        leaked=lab.train([r["text"] for r in altered],1)[0]
        self.assertEqual(leaked.merges,[(122,122)])
        self.assertNotEqual(leaked.merges,lab.train_records(RECORDS,1)[0].merges)

    def test_unseen_utf8_and_all_256_base_bytes(self):
        model,_=lab.train_records(RECORDS)
        self.assertEqual(model.encode("🙂"),[240,159,153,130])
        self.assertEqual(model.decode(model.encode("学AI🙂")),"学AI🙂")
        self.assertEqual(model.decode_bytes(range(256)),bytes(range(256)))
        self.assertEqual(model.decode(model.encode("e\u0301")),"e\u0301")

    def test_decode_after_joining_incomplete_utf8_pieces(self):
        model,_=lab.train_records(RECORDS)
        self.assertEqual(model.decode([229,173,166]),"学")
        with self.assertRaises(UnicodeDecodeError):
            model.decode([229])
        with self.assertRaises(UnicodeDecodeError):
            model.decode([255])

    def test_whitespace_nul_and_literal_special_text_preserved(self):
        model,_=lab.train_records(RECORDS)
        for text in ["  AI  AI\t\r\n","\x00","<eos>","ＡＩ",""]:
            self.assertEqual(model.decode(model.encode(text)),text)
            self.assertNotIn(256,model.encode(text))

    def test_eos_has_explicit_terminal_contract(self):
        model,_=lab.train_records(RECORDS)
        self.assertEqual(model.encode("",True),[256])
        self.assertEqual(model.encode("AI",True),[257,256])
        self.assertEqual(model.decode([257,256],True),"AI")
        for ids,strip in [([256],False),([256,65],True),([256,256],True)]:
            with self.assertRaises(ValueError):
                model.decode(ids,strip)
        with self.assertRaises(TypeError):
            model.encode("AI",1)

    def test_id_and_text_input_boundaries(self):
        model=lab.ByteBPE()
        for ids in [[True],[65.0],[-1],[257]]:
            with self.assertRaises(ValueError):
                model.decode(ids)
        with self.assertRaises(TypeError):
            model.encode(b"AI")
        with self.assertRaises(UnicodeEncodeError):
            model.encode("\ud800")
        for count in [-1,True,1.5]:
            with self.assertRaises(ValueError):
                lab.train(["AI"],count)
        with self.assertRaises(ValueError):
            lab.train([],2)

    def test_tokenizer_serialization_and_invalid_dependencies(self):
        model,_=lab.train_records(RECORDS)
        restored=lab.ByteBPE.from_dict(json.loads(json.dumps(model.to_dict())))
        self.assertEqual(restored.encode("我学AI AI"),model.encode("我学AI AI"))
        for merges in [[(256,65)],[(257,65)],[(65,73),(65,73)],[(True,65)]]:
            with self.assertRaises(ValueError):
                lab.ByteBPE(merges)
        bad=model.to_dict();bad["normalization"]="NFKC"
        with self.assertRaises(ValueError):
            lab.ByteBPE.from_dict(bad)

    def test_ordered_encoding_matches_priority_oracle(self):
        rng=random.Random(31)
        alphabet=list("aab AI我学") + ["🙂","é","\u0301","\n","\x00"]
        for _ in range(15):
            texts=["".join(rng.choices(alphabet,k=20)) for _ in range(4)]
            model,_=lab.train(texts,15)
            for text in texts+["".join(rng.choices(alphabet,k=25)) for _ in range(5)]:
                ids=model.encode(text)
                self.assertEqual(ids,priority_oracle(text,model.merges))
                self.assertEqual(model.decode(ids),text)

    def test_empty_or_single_byte_documents_stop_without_fake_merges(self):
        for texts in [[""],["a",""],["","b",""]]:
            model,history=lab.train(texts,10)
            self.assertEqual(history,[])
            self.assertEqual(len(model.vocab),256)
        self.assertEqual(lab.train(["AI"],0)[0].encode("AI"),[65,73])

    def test_records_reject_duplicate_ids_bad_split_or_missing_fields(self):
        for records in [
            RECORDS+[RECORDS[0]], [{"id":"x","split":"unknown","text":"AI"}],
            [{"id":"x","split":[],"text":"AI"}], [{"id":"x","split":"train"}],
            [{"id":"x","split":"test","text":"AI"}]]:
            with self.assertRaises(ValueError):
                lab.validate_records(records)

    def test_save_reload_and_refuse_overwrite(self):
        model,report=lab.make_report(RECORDS)
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"new"
            lab.save_output(dest,model,report)
            before={p.name:p.read_bytes() for p in dest.iterdir()}
            reloaded=lab.ByteBPE.from_dict(json.loads((dest/"tokenizer.json").read_text(encoding="utf-8")))
            self.assertEqual(reloaded.encode("AI AI"),[258,257])
            with self.assertRaises(FileExistsError):
                lab.save_output(dest,model,report)
            self.assertEqual(before,{p.name:p.read_bytes() for p in dest.iterdir()})

    def test_cli_default_no_files_and_no_cwd_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=subprocess.run([sys.executable,"-B","-X","utf8",str(lab.HERE/"text_tokenization.py")],
                             cwd=tmp,capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(r.returncode,0,r.stderr)
            result=json.loads(r.stdout)
            self.assertEqual(result["vocabulary_size"],259)
            self.assertTrue(all(r["roundtrip"] for r in result["records"]))
            self.assertEqual(list(Path(tmp).iterdir()),[])


if __name__=="__main__":
    unittest.main(verbosity=2)
