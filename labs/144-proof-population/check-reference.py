import argparse,copy
from common import new_output,write
from witnesses import merge_witness,grid_witness,is_rectangle
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args()
initial=[1,4,1,8,1];bad=[{'index':0,'result':8},{'index':1,'result':16},{'index':0,'result':32},{'index':0,'result':64}];good=[{'index':1,'result':8},{'index':0,'result':16},{'index':1,'result':16},{'index':0,'result':32}]
lose=merge_witness(initial,bad,True);win=merge_witness(initial,good,True);assert lose['legal'] and not lose['winning'] and win['winning']
holes=[1,3,0,2];boxes=[[0,1,0,0],[0,0,2,3],[1,2,1,2],[2,3,3,3],[3,3,0,1]];grid=grid_witness(4,holes,boxes);assert grid['tiles']==5 and is_rectangle([[0,0],[1,0]]) and not is_rectangle([[0,0],[2,0]])
rejects=[]
def reject(name,fn):
 try:fn()
 except ValueError:rejects.append(name);return
 raise AssertionError('Invalid witness accepted: '+name)
reject('bool_input',lambda:merge_witness([True,2],[{'index':0,'result':4}]))
reject('not_power2',lambda:merge_witness([3,2],[{'index':0,'result':4}]))
reject('equal_not_greater',lambda:merge_witness([1,2],[{'index':0,'result':2}]))
reject('bool_index',lambda:merge_witness([1,2],[{'index':False,'result':4}]))
reject('outside_pair',lambda:merge_witness([1,2],[{'index':1,'result':4}]))
reject('missing_move',lambda:merge_witness([1,2],[]))
reject('not_greedy',lambda:merge_witness([1,2,8],[{'index':1,'result':16},{'index':0,'result':32}],True))
reject('greedy_oversized_result',lambda:merge_witness([1,2],[{'index':0,'result':8}],True))
reject('duplicate_hole_column',lambda:grid_witness(4,[1,1,0,2],boxes))
reject('rectangle_crosses_hole',lambda:grid_witness(4,holes,[[0,1,0,1]]+boxes[1:]))
reject('overlap',lambda:grid_witness(4,holes,boxes+[boxes[0]]))
reject('missing_tile',lambda:grid_witness(4,holes,boxes[:-1]))
reject('out_of_bounds',lambda:grid_witness(4,holes,[[-1,1,0,0]]+boxes[1:]))
reject('bool_coordinate',lambda:grid_witness(4,holes,[[False,1,0,0]]+boxes[1:]))
result={'passed':True,'losing_greedy_witness':lose,'winning_greedy_witness':win,'grid':grid,'grid_rectangles':boxes,'row_permutation_not_rectangle':True,'rejection_cases':rejects,'scope':'Finite certificates; does not solve the original n2025 board or prove a winning strategy for every row'}
out=new_output(a.out);write(out/'results.json',result);print({'passed':True,'negative_cases':len(rejects),'greedy_finals':[lose['final'],win['final']],'grid_tiles':5})
