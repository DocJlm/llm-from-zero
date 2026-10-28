"""Meaningful behavior checks independent of saved source/output hashes."""
import math,unittest
from common import loads
from oracle import answer,interpret
from corpus import encode,matches
from rules import predict
from mechanisms import report,image_geometry
class Contracts(unittest.TestCase):
 def test_all_predicate_membership(self):
  expected=[[False,False,True,True],[False,True,False,True],[False,False,False,True],[False,True,True,False]]
  for p in range(4):
   for f in range(4):self.assertEqual(matches(f,p),expected[p][f])
 def test_hand_count_and_wrong_zone(self):
  for p,count in enumerate([2,2,1,2]):
   tokens=encode([[0,1,2,3],[0,0,0,0]],0,p)
   self.assertEqual(answer(tokens)['count'],count);self.assertEqual(predict(tokens,'full'),16+count);self.assertEqual(predict(tokens,'wrong-zone'),16)
 def test_relevant_and_irrelevant(self):
  a=encode([[3,3,0,0],[0]*4],0,2);b=a[:];b[2]=12;c=a[:];c[8]=15
  self.assertEqual(answer(a)['count']-answer(b)['count'],1);self.assertEqual(answer(a),{**answer(c),'zone_counts':[2,0]})
 def test_invalid_grammar(self):
  original=encode([[0]*4,[0]*4],0,0)
  for index,value in [(0,True),(1,4),(2,33),(-4,7),(-3,2),(-2,12),(-1,2)]:
   changed=original[:];changed[index]=value
   with self.assertRaises((ValueError,IndexError)):interpret(changed)
 def test_json_rejections(self):
  for text in ['{"x":1,"x":2}','{"x":NaN}','[1e999]']:
   with self.assertRaises(ValueError):loads(text)
 def test_layer_order_and_pruning(self):
  groups={x['name']:x for x in report()['groups']}
  self.assertEqual(groups['layer_order']['output'],[5,7]);self.assertEqual(groups['layer_order']['reordered_output'],[7,3])
  x=groups['SwiGLU_axes']
  for a,b in zip(x['pruned'],x['masked']):self.assertAlmostEqual(a,b,places=12)
  self.assertNotEqual(x['pruned'],x['mismatched_down'])
 def test_soft_gradient_finite_difference(self):
  x={a['name']:a for a in report()['groups']}['soft_teacher_tail'];logits=[.5,-.25,.1]
  def objective(z):
   normalizer=sum(math.exp(v) for v in z)
   return sum(p*(math.log(p)-v+math.log(normalizer)) for p,v in zip([.6,.3,.1],z))
  for i,g in enumerate(x['soft_gradient']):
   hi=logits[:];lo=logits[:];hi[i]+=1e-6;lo[i]-=1e-6
   self.assertAlmostEqual((objective(hi)-objective(lo))/2e-6,g,places=8)
  self.assertAlmostEqual(x['soft_CE']-x['forward_KL'],x['teacher_entropy'],places=12)
 def test_image_order_and_resources(self):
  groups={x['name']:x for x in report()['groups']}
  self.assertEqual(groups['image_merge_order']['merged_channel_then_patch'],[[0,1,10,11,100,101,110,111],[2,3,12,13,102,103,112,113]])
  self.assertEqual(groups['image_placeholders']['cases'][-1]['image_vectors'],3025)
  self.assertEqual(groups['image_placeholders']['cases'][-1]['language_tokens'],3080)
  self.assertEqual([x['parameters'] for x in groups['resource_budget']['models']],[449952,152256,49488])
 def test_invalid_image_geometry(self):
  for h,w in [(0,1540),(1540,0),(-28,28),(29,28),(True,28)]:
   with self.assertRaises(ValueError):image_geometry(h,w)
if __name__=='__main__':unittest.main()
