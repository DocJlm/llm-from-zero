"""Small numerical and boundary checks, not a language capability benchmark."""

import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import torch
from torch import nn
from torch.nn import functional as F
import language_objectives as lab

RECORDS=json.loads((lab.HERE/"corpus.json").read_text(encoding="utf-8"))


class ObjectiveChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lab.configure()

    def test_lookup_onehot_and_counted_gradient(self):
        r=lab.embedding_probe()
        self.assertEqual(r["lookup"],r["onehot_product"])
        self.assertEqual(r["lookup_gradient"],[[1.,1.],[2.,2.],[2.,2.],[1.,1.]])
        self.assertEqual(r["lookup_gradient"],r["onehot_gradient"])

    def test_duplicate_ids_accumulate_unequal_upstream_gradients(self):
        e=nn.Embedding(4,2,dtype=torch.float64)
        e(torch.tensor([1,1,2])).backward(torch.tensor([[1.,0.],[2.,3.],[-1.,4.]],dtype=torch.float64))
        self.assertEqual(e.weight.grad.tolist(),[[0.,0.],[3.,3.],[-1.,4.],[0.,0.]])

    def test_padding_lookup_suppression_and_manual_values(self):
        r=lab.padding_and_tying_probe()
        self.assertEqual(r["lookup_only_gradient"][0],[0.,0.])
        self.assertEqual(r["lookup_only_gradient"][1],[1.,1.])
        self.assertEqual(r["manually_changed_padding_output"],[[9.,9.]])

    def test_tied_output_path_changes_padding_gradient(self):
        r=lab.padding_and_tying_probe()
        p0=r["tied_probability"][0][0]
        torch.testing.assert_close(torch.tensor(r["tied_gradient"][0],dtype=torch.float64),
                                   torch.tensor([p0,2*p0],dtype=torch.float64))
        self.assertGreater(p0,0.)

    def test_parameter_identity_is_different_from_copy(self):
        e=nn.Embedding(4,2,dtype=torch.float64)
        head=nn.Linear(2,4,bias=False,dtype=torch.float64)
        with torch.no_grad():
            head.weight.copy_(e.weight)
        self.assertIsNot(head.weight,e.weight)
        model=nn.ModuleDict({"embedding":e,"head":head})
        self.assertEqual(sum(p.numel() for p in model.parameters()),16)
        head.weight=e.weight
        self.assertEqual(sum(p.numel() for p in model.parameters()),8)
        self.assertIs(head.weight,e.weight)

    def test_tokenizer_fixed_ids_and_bos_pad_are_separate(self):
        self.assertEqual(lab.tokenizer().encode("AI A"),[258,65])
        self.assertEqual(lab.documents([{"id":"a","text":"AI A"}]),[[260,258,65,256]])
        self.assertEqual(lab.VOCAB,261)
        with self.assertRaises(ValueError):
            lab.tokenizer().decode([lab.BOS])

    def test_exact_shift_and_padding(self):
        b=lab.padded_batch(RECORDS[:2])
        self.assertEqual(b["x"].tolist(),[[260,257,259],[260,258,65]])
        self.assertEqual(b["y"].tolist(),[[257,256,-100],[258,65,256]])
        self.assertEqual(b["lengths"],[2,3])
        self.assertEqual(int(b["loss_valid"].sum()),5)
        self.assertFalse((b["x"]==lab.IGNORE).any())

    def test_empty_document_still_predicts_eos(self):
        b=lab.padded_batch([{"id":"empty","text":""}])
        self.assertEqual(b["x"].tolist(),[[lab.BOS]])
        self.assertEqual(b["y"].tolist(),[[lab.EOS]])
        self.assertEqual(int(b["loss_valid"].sum()),1)

    def test_full_batch_eos_and_valid_count(self):
        b=lab.padded_batch(RECORDS)
        self.assertEqual(tuple(b["x"].shape),(3,8))
        self.assertEqual(b["lengths"],[2,3,8])
        self.assertEqual(int(b["loss_valid"].sum()),13)
        for i,n in enumerate(b["lengths"]):
            self.assertEqual(b["y"][i,n-1],lab.EOS)
            self.assertTrue((b["y"][i,n:]==lab.IGNORE).all())

    def test_packed_cross_document_target_mask(self):
        b=lab.packed_batch(RECORDS[:2])
        self.assertEqual(b["x"].tolist(),[260,257,256,260,258,65])
        self.assertEqual(b["y"].tolist(),[257,256,-100,258,65,256])
        self.assertEqual(int(b["loss_valid"].sum()),5)
        self.assertEqual(b["input_doc_ids"].tolist(),[0,0,0,1,1,1])

    def test_causal_visibility_and_document_isolation(self):
        allowed=lab.packed_batch(RECORDS[:2])["allowed_context"]
        self.assertEqual(allowed.to(torch.long).tolist(),[
            [1,0,0,0,0,0],[1,1,0,0,0,0],[1,1,1,0,0,0],
            [0,0,0,1,0,0],[0,0,0,1,1,0],[0,0,0,1,1,1]])
        self.assertFalse(allowed.triu(diagonal=1).any())
        self.assertFalse(allowed[3:,:3].any())

    def test_hand_loss_gradient_and_reduction(self):
        r=lab.loss_probe()
        self.assertAlmostEqual(r["loss"],math.log(2),places=14)
        self.assertEqual(r["count"],2)
        torch.testing.assert_close(torch.tensor(r["gradient"],dtype=torch.float64),
                                   torch.tensor([[[-.25,.125,.125],[.125,-.25,.125],[0.,0.,0.]]],dtype=torch.float64))
        self.assertAlmostEqual(sum(r["each"][0])/3,2*math.log(2)/3,places=14)

    def test_ignored_logits_cannot_change_valid_loss_or_gradient(self):
        scores=torch.tensor([[[1.,2.,3.],[4.,5.,6.]]],dtype=torch.float64,requires_grad=True)
        labels=torch.tensor([[2,-100]])
        loss,_,_=lab.masked_ce(scores,labels)
        loss.backward()
        self.assertEqual(scores.grad[0,1].tolist(),[0.,0.,0.])
        changed=scores.detach().clone();changed[0,1]=torch.tensor([1000.,-1000.,100.])
        other,_,_=lab.masked_ce(changed,labels)
        self.assertEqual(loss.item(),other.item())

    def test_ignored_position_does_not_remove_output_class(self):
        logits=torch.zeros(1,2,3,dtype=torch.float64,requires_grad=True)
        loss,_,_=lab.masked_ce(logits,torch.tensor([[0,-100]]))
        self.assertAlmostEqual(loss.item(),math.log(3),places=14)
        loss.backward()
        self.assertAlmostEqual(logits.grad[0,0,2].item(),1/3,places=14)

    def test_ignored_output_can_still_have_input_context_gradient(self):
        r=lab.loss_probe()["ignored_context_example"]
        self.assertEqual(r["logits_gradient"][0][0],[0.,0.])
        expected=-2/(1+math.exp(6))
        self.assertAlmostEqual(r["input_gradient"][0][0],expected,places=14)
        self.assertAlmostEqual(r["input_gradient"][1][0],expected,places=14)

    def test_all_ignored_nonfinite_and_bad_shapes_rejected(self):
        z=torch.zeros(1,2,3,dtype=torch.float64)
        for y in [torch.full((1,2),-100,dtype=torch.long),torch.tensor([[3,0]]),
                  torch.tensor([[-1,0]]),torch.tensor([[0.,1.]]),torch.tensor([0,1])]:
            with self.assertRaises(ValueError):
                lab.masked_ce(z,y)
        for value in [float("nan"),float("inf")]:
            bad=z.clone();bad[0,0,0]=value
            with self.assertRaises(ValueError):
                lab.masked_ce(bad,torch.tensor([[0,1]]))

    def test_noncontiguous_logits_and_alternative_class_axis(self):
        raw=torch.arange(18,dtype=torch.float64).reshape(1,3,6)/10
        z=raw.transpose(1,2)
        self.assertFalse(z.is_contiguous())
        labels=torch.tensor([[0,1,2,-100,1,0]])
        actual,_,_=lab.masked_ce(z,labels)
        expected=F.cross_entropy(z.transpose(1,2),labels,ignore_index=-100)
        torch.testing.assert_close(actual,expected)

    def test_packed_and_padded_loss_equal_for_current_token_model(self):
        model=lab.TokenBigram()
        padded=lab.padded_batch(RECORDS[:2]);packed=lab.packed_batch(RECORDS[:2])
        a,_,_=lab.masked_ce(model(padded["x"]),padded["y"])
        b,_,_=lab.masked_ce(model(packed["x"].unsqueeze(0)),packed["y"].unsqueeze(0))
        torch.testing.assert_close(a,b,rtol=0,atol=1e-14)

    def test_one_step_changes_parameters_and_decreases_this_loss(self):
        r=lab.one_step(RECORDS)
        self.assertEqual(r["parameter_count"],1566)
        self.assertLess(r["loss_after"],r["loss_before"])
        self.assertGreater(r["loss_after"],math.log(261))
        for name in r["before"]:
            expected=torch.tensor(r["before"][name],dtype=torch.float64)-r["lr"]*torch.tensor(r["parameter_gradients"][name],dtype=torch.float64)
            torch.testing.assert_close(torch.tensor(r["after"][name],dtype=torch.float64),expected,rtol=0,atol=0)

    def test_actual_embedding_and_head_gradients_match_difference(self):
        batch=lab.padded_batch(RECORDS)
        model=lab.TokenBigram()
        loss,_,_=lab.masked_ce(model(batch["x"]),batch["y"]);loss.backward()
        for p,row,col in [(model.embedding.weight,260,0),(model.head.weight,257,1)]:
            analytic=p.grad[row,col].item();original=p[row,col].item()
            with torch.no_grad():
                p[row,col]=original+1e-5
                plus=lab.masked_ce(model(batch["x"]),batch["y"])[0].item()
                p[row,col]=original-1e-5
                minus=lab.masked_ce(model(batch["x"]),batch["y"])[0].item()
                p[row,col]=original
            self.assertAlmostEqual(analytic,(plus-minus)/2e-5,places=8)

    def test_document_validation(self):
        for records in [[],RECORDS+[RECORDS[0]],[{"id":"a"}],[{"id":"","text":"AI"}]]:
            with self.assertRaises(ValueError):
                lab.documents(records)

    def test_new_directory_only_and_default_cli_has_no_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/"saved"
            report={"arithmetic_probe":lab.embedding_probe()}
            lab.save_output(directory,report)
            before=(directory/"report.json").read_bytes()
            with self.assertRaises(FileExistsError):
                lab.save_output(directory,report)
            self.assertEqual(before,(directory/"report.json").read_bytes())
            cli=subprocess.run([sys.executable,"-B","-X","utf8",str(lab.HERE/"language_objectives.py")],
                               cwd=tmp,capture_output=True,text=True,encoding="utf-8")
            self.assertEqual(cli.returncode,0,cli.stderr)
            self.assertEqual(json.loads(cli.stdout)["valid_positions"],13)
            self.assertEqual([p.name for p in Path(tmp).iterdir()],["saved"])


if __name__=="__main__":
    unittest.main(verbosity=2)
