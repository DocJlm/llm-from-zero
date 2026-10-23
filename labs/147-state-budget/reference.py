"""Standard-library scalar oracle, independent of state_core and Torch."""
def scalar_scan(x,a,b,c,initial,valid,reset):
 state=[row[:] for row in initial];out=[]
 for i in range(len(x)):
  if not valid[i]:out.append([0.]*len(initial));continue
  new=[]
  for p in range(len(initial)):
   new.append([(0. if reset[i] else a[i]*state[p][n])+x[i][p]*b[i][n] for n in range(len(initial[0]))])
  state=new;out.append([sum(state[p][n]*c[i][n] for n in range(len(c[i]))) for p in range(len(initial))])
 return out,state
def objective(*args):
 y,s=scalar_scan(*args);return sum(v*v for row in y+s for v in row)
