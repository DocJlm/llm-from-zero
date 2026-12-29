// Fixed expert assignment in Lab76; ordering is explicit at both owners.
const X = [[1,2],[-1,3],[2,-2],[3,1]]
const W = [[[1,2],[-1,1]],[[2,-1],[1,3]],[[-2,1],[2,1]],[[3,2],[1,-2]]]
const G = [[1,-1],[2,1],[-1,2],[1,3]]
const experts = [0,2,1,2,0,1,0,2]
const gates = [.25,.75,.5,.5,.75,.25,.5,.5]

const routes = experts.map((expert,id)=>{
  const token = Math.floor(id/2)
  const gate = gates[id]
  const z = W[expert].map(row=>row[0]*X[token][0]+row[1]*X[token][1])
  const dx = [0,1].map(j=>gate*(W[expert][0][j]*G[token][0]+W[expert][1][j]*G[token][1]))
  return {id,token,expert,gate,src:Math.floor(token/2),dst:Math.floor(expert/2),
    z,weighted:z.map(v=>gate*v),dx}
})
const packed = routes.slice().sort((a,b)=>a.src-b.src || a.dst-b.dst || a.expert-b.expert || a.id-b.id)

export function expertRoute(id) {
  if (!Number.isInteger(id) || id<0 || id>=routes.length) throw new RangeError('请选择一条有效路径')
  const row = routes[id]
  const source = packed.filter(r=>r.src===row.src)
  const received = packed.filter(r=>r.dst===row.dst)
  const ordered = received.slice().sort((a,b)=>a.expert-b.expert || a.src-b.src || a.id-b.id)
  const stages = [source,received,ordered,received,source].map(xs=>xs.map(r=>r.id))
  const other = routes.find(r=>r.token===row.token && r.id!==id)
  const sum = key => row[key].map((v,j)=>v+other[key][j])
  return {...row,stages,other:other.id,y:sum('weighted'),totalDx:sum('dx')}
}
