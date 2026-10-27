"""Small behavioral counterexamples; run `python -B -m unittest -v test_contracts`."""
import unittest
from fractions import Fraction
from common import loads, integer
from oracle import interpret
from rules import predict
from mechanisms import direct, reach, Ring, chunked, weighted, top2, generate_fixed

class Contracts(unittest.TestCase):
    def test_json_rejects_hidden_ambiguity(self):
        for text in ['{"x":1,"x":2}','[NaN]','[Infinity]','[-Infinity]','[1e999]']:
            with self.subTest(text=text),self.assertRaises(ValueError):loads(text)
        with self.assertRaises(ValueError):integer(True,0,7,'token')

    def test_window_self_and_multilayer_propagation(self):
        self.assertEqual(direct(5,3),[3,4,5])
        self.assertEqual(reach(15,4,2),list(range(9,16)))
        self.assertEqual(reach(15,1,5),[15])
        self.assertNotIn(8,reach(15,4,2))

    def test_absolute_position_and_reset(self):
        ring=Ring(3)
        for i in range(7):ring.append(100+i)
        self.assertEqual(ring.slots,[(6,106),(4,104),(5,105)])
        self.assertEqual([p for p,v in ring.valid()],[4,5,6])
        ring.reset();ring.append(999)
        self.assertEqual(ring.valid(),[(0,999)])

    def test_early_chunk_query_needs_old_cache(self):
        values=[-2,7,3,10,5,1,9]
        wanted=[weighted(q,[(k,values[k]) for k in range(max(0,q-2),q+1)]) for q in range(7)]
        self.assertEqual(chunked(values,3,[2,5]),wanted)
        # Overwriting with the last W entries before query q=2 loses every causal value.
        overwritten=[(k,values[k]) for k in range(4,7)]
        self.assertEqual([(p,v) for p,v in overwritten if 2-3<p<=2],[])

    def test_pair_outside_receptive_field(self):
        events=[(k,k) for k in range(8)]+[(1,2)]*24
        original=[1]+[x for k,v in events for x in [6+k,14+v,3]]+[4,6,5]
        changed=original[:];changed[2]=21
        self.assertEqual(original[-31:],changed[-31:])
        self.assertNotEqual(interpret(original)['answer'],interpret(changed)['answer'])
        self.assertIsNone(predict(original,'window16'))
        self.assertEqual(predict(original,'full'),14)
        # Exactly enough visible complete records: nearest target at q-4.
        short=[1]+[x for k in range(8) for x in [6+k,14+k,3]]+[4,13,5]
        self.assertEqual(predict(short,'window8'),21)

    def test_selected_softmax_and_empty_expert(self):
        selected,weights,value=top2([3,1,-1,0,-2,2,-3,-4],[[1,0],[0,1],[2,1],[-1,2],[1,-2],[3,1],[-2,-1],[0,3]])
        self.assertEqual(selected,[0,5]);self.assertAlmostEqual(sum(weights),1)
        self.assertAlmostEqual(value[0],1+2*weights[1]);self.assertAlmostEqual(value[1],weights[1])
        self.assertEqual(top2([0]*8,[[1] for _ in range(8)])[0],[0,1])
        self.assertNotEqual((Fraction(1,4)*2)**2,Fraction(1,4)*2**2)

    def test_generation_eos_is_additional_budget(self):
        self.assertEqual(generate_fixed([14,2,18,19],0),[])
        self.assertEqual(generate_fixed([14,2,18,19],1),[14])
        self.assertEqual(generate_fixed([14,2,18,19],4),[14,2])

if __name__=='__main__':unittest.main()
