"""Finite witness contracts: legal moves and preserved geometry, not general strategies."""
def integer(x):return type(x) is int
def power2(x):return integer(x) and 0<x<=2**40 and x&(x-1)==0
def merge_witness(initial,moves,greedy=False):
 if type(initial) is not list or not 1<=len(initial)<=16 or not all(power2(x) for x in initial) or type(moves) is not list or len(moves)!=len(initial)-1:raise ValueError('Merge input schema')
 row=initial[:];trace=[]
 for m in moves:
  if type(m) is not dict or set(m)!={'index','result'} or not integer(m['index']) or not 0<=m['index']<len(row)-1 or not power2(m['result']):raise ValueError('Move schema')
  i=m['index'];left,right=row[i:i+2]
  if m['result']<=max(left,right):raise ValueError('New power must exceed both operands')
  if greedy and (max(left,right)!=min(max(row[j:j+2]) for j in range(len(row)-1)) or m['result']!=2*max(left,right)):raise ValueError('Not the specified greedy strategy')
  before=row;row=row[:i]+[m['result']]+row[i+2:];trace.append({'before':before,'move':m,'after':row})
 return {'legal':True,'winning':row[0]<4*sum(initial),'initial_sum':sum(initial),'strict_limit':4*sum(initial),'final':row[0],'trace':trace}
def is_rectangle(cells):
 if type(cells) is not list or not cells or any(type(p) is not list or len(p)!=2 or not all(integer(x) for x in p) for p in cells):return False
 points={tuple(p) for p in cells}
 if len(points)!=len(cells):return False
 rs=[r for r,c in points];cs=[c for r,c in points];return len(points)==(max(rs)-min(rs)+1)*(max(cs)-min(cs)+1)
def grid_witness(n,holes,rectangles):
 if not integer(n) or not 1<=n<=8 or type(holes) is not list or len(holes)!=n or not all(integer(x) and 0<=x<n for x in holes) or len(set(holes))!=n or type(rectangles) is not list:raise ValueError('Grid schema')
 empty={(r,holes[r]) for r in range(n)};covered=set()
 for box in rectangles:
  if type(box) is not list or len(box)!=4 or not all(integer(x) for x in box):raise ValueError('Rectangle schema')
  r0,r1,c0,c1=box
  if not 0<=r0<=r1<n or not 0<=c0<=c1<n:raise ValueError('Rectangle bounds')
  cells={(r,c) for r in range(r0,r1+1) for c in range(c0,c1+1)}
  if cells&empty or cells&covered:raise ValueError('Hole coverage or overlap')
  covered|=cells
 if len(covered)!=n*n-n:raise ValueError('Uncovered cells beyond prescribed holes')
 return {'legal':True,'n':n,'tiles':len(rectangles),'covered_cells':len(covered),'holes':holes}
