from pathlib import Path
from fractions import Fraction as F
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def replay(original,choices):
 row=list(original);S=sum(row);M=(S-1).bit_length();trace=[]
 for i in choices:
  maxima=[max(row[j],row[j+1]) for j in range(len(row)-1)];assert 0<=i<len(maxima) and maxima[i]==min(maxima)
  pair=row[i:i+2];value=2*max(pair);assert all(x>0 and x&(x-1)==0 for x in row)
  nextrow=row[:i]+[value]+row[i+2:];trace.append({'before':row,'chosen_index_zero_based':i,'pair':pair,'new_value':value,'after':nextrow,'sum_before':sum(row),'sum_after':sum(nextrow),'bound':2**(M+1)})
  row=nextrow
 assert len(row)==1;return {'initial':original,'initial_sum':S,'M':M,'strict_win_limit':4*S,'final':row[0],'wins':row[0]<4*S,'steps':trace}
bad=replay([1,4,1,8,1],[0,1,0,0]);good=replay([1,4,1,8,1],[1,0,1,0]);assert bad['final']==64 and not bad['wins'] and good['final']==32 and good['wins']
step=next(x for x in bad['steps'] if x['sum_before']<=x['bound']<x['sum_after']);lo,hi=sorted(step['pair']);X=hi-lo;L=step['bound']-step['sum_before'];U=step['bound']-sum(step['pair']);assert (X,L,U)==(8,7,8) and X>L and L<=U and not X>U
source=json.loads((D/'output-claims-check-v2.json').read_bytes());assert source['passed'];tile=source['groups']['IMO-P6']['counterexample_to_generalized_bound'];assert tile['n']==4 and tile['minimum']==5
grid=[['.' for _ in range(4)] for _ in range(4)]
for r,c in enumerate(tile['hole_columns']):grid[r][c]='x'
for label,(r0,r1,c0,c1) in zip('ABCDE',tile['rectangles_zero_based_inclusive']):
 assert 0<=r0<=r1<4 and 0<=c0<=c1<4
 for r in range(r0,r1+1):
  for c in range(c0,c1+1):assert grid[r][c]=='.';grid[r][c]=label
assert all('.' not in row and row.count('x')==1 for row in grid) and all(sum(grid[r][c]=='x' for r in range(4))==1 for c in range(4))
for label in 'ABCDE':
 cells=[(r,c) for r in range(4) for c in range(4) if grid[r][c]==label];rs=[x[0] for x in cells];cs=[x[1] for x in cells];assert len(cells)==(max(rs)-min(rs)+1)*(max(cs)-min(cs)+1)
g=source['groups']['USAMO-P3']['rational_configurations'][0];assert F(g['printed_p60_linear_equation_residual'])!=0 and F(g['corrected_equation_residual'])==0 and F(g['tangency_polynomial_residual'])==0
report={'passed':True,'raw_value_bad_greedy_trace':bad,'raw_value_good_greedy_trace':good,'real_inference_counterexample':{'X':X,'L':L,'U':U,'source_step':step},'grid_witness':{'rows':[''.join(row) for row in grid],'legend':'x uncovered; each letter one closed axis-aligned rectangle','rectangles':tile['rectangles_zero_based_inclusive'],'one_uncovered_each_row_and_column':True,'five_rectangles':True,'scope':'Valid upper bound5 atn4; optimality comes from separate full exact-cover enumeration. Does not solve2025.'},'geometric_sign_example':g,'scope':'Independent raw-value and cell-by-cell witness replay; no model/API calls.'}
p=D/'witness-check-v2.json';assert not p.exists();p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'bad_final':64,'good_final':32,'strict_win_limit':60,'grid_rows':report['grid_witness']['rows']}))
