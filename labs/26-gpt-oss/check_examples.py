"""Meaningful CPU checks; no upstream source or model dependency."""
import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import gpt_oss_evidence as lab


class MechanismChecks(unittest.TestCase):
    def test_all_fp4_codes_and_signs(self):
        packed = [i | ((15-i)<<4) for i in range(16)]
        out = lab.decode_block({"packed":packed,"scale_byte":127})
        expected = [0,.5,1,1.5,2,3,4,6,-0.,-.5,-1,-1.5,-2,-3,-4,-6]
        for i in range(16):
            self.assertEqual(out[2*i],expected[i])
            self.assertEqual(out[2*i+1],expected[15-i])
        self.assertEqual(math.copysign(1,out[16]),-1)

    def test_scale_is_shared_power_of_two(self):
        out = lab.decode_block({"packed":[0x21]*16,"scale_byte":128})
        self.assertEqual(out,[1.,2.]*16)
        self.assertEqual((16*8+8)/32,4.25)

    def test_exact_grid_round_trip(self):
        values = [-6,-4,-3,-2,-1.5,-1,-.5,0,.5,1,1.5,2,3,4,6]
        result = lab.quantize_rows([values])
        self.assertEqual(result["decoded"],[values])
        self.assertEqual(result["mse"],0)
        self.assertEqual(result["padding_values"],17)
        self.assertEqual(result["payload_bytes"],17)

    def test_ties_choose_smaller_magnitude(self):
        block = lab.encode_block([1.25,-1.25,6.]+[0.]*29)
        self.assertEqual(lab.decode_block(block)[:3],[1.,-1.,6.])

    def test_zero_block_and_scale_boundaries(self):
        result = lab.encode_block([0.]*32)
        self.assertEqual(result,{"packed":[0]*16,"scale_byte":127})
        for e in [-127,-30,0,30,127]:
            value = math.ldexp(6.,e)
            self.assertEqual(lab.encode_block([value]*32)["scale_byte"],e+127)
        self.assertEqual(lab.decode_block(lab.encode_block([5e-324]*32)),[0.]*32)
        with self.assertRaises(ValueError):lab.encode_block([math.ldexp(6.,128)]*32)

    def test_padding_is_per_row(self):
        result=lab.quantize_rows([[1.]*33,[2.]*33])
        self.assertEqual((result["logical_values"],result["stored_slots"],result["padding_values"]),(66,128,62))
        self.assertEqual(result["payload_bytes"],68)
        self.assertNotEqual(result["payload_bytes"],((66+31)//32)*17)
        self.assertEqual([len(r) for r in result["decoded"]],[33,33])

    def test_quantizer_does_not_mutate_inputs(self):
        rows=[[.1]*33,[.2]*33];before=copy.deepcopy(rows)
        lab.quantize_rows(rows)
        self.assertEqual(rows,before)

    def test_outlier_changes_unchanged_prefix_error(self):
        report=lab.build_report();a=report["quantization"]["small"];b=report["quantization"]["one_outlier"]
        self.assertEqual(a["input"][0][:31],b["input"][0][:31])
        self.assertEqual(a["blocks"][0][0]["scale_byte"],125)
        self.assertEqual(b["blocks"][0][0]["scale_byte"],129)
        self.assertLess(a["unchanged_first_31_mse"],b["unchanged_first_31_mse"])
        self.assertEqual(b["decoded"][0], [0.]*31+[24.])

    def test_invalid_quantizer_inputs(self):
        for data in [[],[[]],[[1],[1,2]],[[True]],[[float('inf')]],[[float('nan')]],[[10**10000]]]:
            with self.assertRaises(ValueError):lab.quantize_rows(data)
        for block in [{"packed":[0]*15,"scale_byte":127},{"packed":[256]*16,"scale_byte":127},
                      {"packed":[False]*16,"scale_byte":127},{"packed":[0]*16,"scale_byte":255}]:
            with self.assertRaises(ValueError):lab.decode_block(block)

    def test_sink_hand_calculation(self):
        for n in [1,2,3]:
            result=lab.sink_attention([0.]*n,[1.]*n,0.)
            self.assertAlmostEqual(result["output"],n/(n+1))
            self.assertAlmostEqual(result["real_weight_sum"]+result["sink_weight"],1.)

    def test_sink_shift_invariance_and_extremes(self):
        a=lab.sink_attention([1.,2.],[2.,4.],3.)
        b=lab.sink_attention([1001.,1002.],[2.,4.],1003.)
        self.assertEqual(a,b)
        extreme=lab.sink_attention([-1000.,1000.],[2.,4.],1000.)
        self.assertEqual(extreme["weights"],[0.,.5])
        self.assertEqual(extreme["output"],2.)
        # Adding the constant only to real logits changes their mass versus the sink.
        self.assertNotEqual(a,lab.sink_attention([2.,3.],[2.,4.],3.))

    def test_sink_input_boundaries(self):
        for scores,values,sink in [([],[],0),([1],[1,2],0),([True],[1],0),([1],[1],float('inf'))]:
            with self.assertRaises(ValueError):lab.sink_attention(scores,values,sink)

    def test_window_contains_current_and_never_future(self):
        for p in [0,127,128,129]:
            result=lab.visible_positions(p,128)
            self.assertEqual(result[-1],p)
            self.assertEqual(len(result),min(p+1,128))
        self.assertEqual(lab.visible_positions(128,128)[0],1)
        self.assertEqual(lab.visible_positions(2),[0,1,2])
        for p,w in [(-1,128),(1,0),(True,128),(1,True)]:
            with self.assertRaises(ValueError):lab.visible_positions(p,w)

    def test_tiny_model_affine_count_and_padding(self):
        c={"layers":2,"experts":2,"selected":1,"width":2,"expert_width":3,
           "vocab_rows":5,"query_heads":2,"kv_heads":1,"head_width":1,"window":2}
        result=lab.parameter_ledger(c)
        self.assertEqual(result["attention_per_layer"],22)
        self.assertEqual(result["total"],186)
        self.assertEqual(result["paper_active_excluding_input_embedding"],124)
        self.assertEqual(result["matrix_padding_values"],952)
        self.assertEqual(result["conditional_mxfp4_payload_bytes"],772)

    def test_model_counts_match_prior_meta_verification(self):
        rows=lab.build_report()["models"]
        self.assertEqual([r["parameters"]["total"] for r in rows],[116829156672,20914757184])
        self.assertEqual([r["parameters"]["paper_active_excluding_input_embedding"] for r in rows],[5132849472,3608307264])
        self.assertTrue(all(r["parameters"]["matrix_padding_values"]==0 for r in rows))

    def test_cache_capacity_scaling_and_short_window(self):
        c=lab.build_report()["models"][0]["config"]
        a=lab.cache_ledger(c,131072)
        self.assertEqual(a["reference_full_allocation_gib"],9.)
        self.assertEqual(a["hypothetical_rolling_gib"],4.50439453125)
        b=lab.cache_ledger(c,131072,batch=2,element_bytes=1)
        self.assertEqual(a["reference_full_allocation_bytes"],b["reference_full_allocation_bytes"])
        short=lab.cache_ledger(c,64)
        self.assertEqual(short["reference_full_allocation_bytes"],short["hypothetical_rolling_bytes"])
        for t,batch,precision in [(0,1,2),(1,True,2),(1,1,0)]:
            with self.assertRaises(ValueError):lab.cache_ledger(c,t,batch,precision)

    def test_configuration_contract(self):
        c=lab.build_report()["models"][0]["config"]
        for change in [{"selected":129},{"kv_heads":3},{"layers":True},{"extra":1}]:
            with self.assertRaises(ValueError):lab.parameter_ledger(c|change)

    def test_cli_default_no_files_and_new_output_only(self):
        program=Path(lab.__file__).resolve()
        with tempfile.TemporaryDirectory(prefix='gpt-oss-lab26-') as tmp:
            work=Path(tmp)
            command=[sys.executable,'-B','-X','utf8',str(program)]
            result=subprocess.run(command,cwd=work,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(list(work.iterdir()),[])
            output=work/'new'
            save=subprocess.run(command+['--output',str(output)],cwd=work,capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(save.returncode,0,save.stderr)
            before=(output/'report.json').read_bytes()
            repeated=subprocess.run(command+['--output',str(output)],cwd=work,capture_output=True,text=True,encoding='utf-8')
            self.assertNotEqual(repeated.returncode,0)
            self.assertEqual((output/'report.json').read_bytes(),before)
            self.assertEqual(json.loads(before)["metadata"]["python"],sys.version.split()[0])


if __name__=='__main__':
    unittest.main(verbosity=2)
