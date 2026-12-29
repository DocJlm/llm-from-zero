// Single-threaded paper pool. No outstanding readers when a request is released.
export function locate({table,n},j,size=2) {
  if(!Number.isSafeInteger(j) || j<0 || j>=n || !Number.isSafeInteger(size) || size<1)
    throw new RangeError('不能读取无效位置')
  const id=table[Math.floor(j/size)]
  if(!Number.isSafeInteger(id) || id<0) throw new RangeError('无对应物理块')
  return [id,j%size]
}

export function blockHistory() {
  const pool = Array.from({length:4},()=>({refs:0,slots:[null,null]}))
  const active = {}
  const history = []
  const empty = () => ({n:0,table:[],pending:null})
  const append = (name,tag,preferred) => {
    const seq = active[name]
    const offset = seq.n%2
    const last = seq.table.at(-1)
    let id = last
    if(!offset || pool[last].refs>1) {
      id = preferred ?? pool.findIndex(b=>b.refs===0)
      if(id===-1) return false
      if(pool[id].refs) throw new Error('块仍有持有者')
      if(offset) {
        pool[id].slots[0]=pool[last].slots[0]
        pool[last].refs--
        seq.table[seq.table.length-1]=id
      } else seq.table.push(id)
      pool[id].refs=1
    }
    pool[id].slots[offset]=tag
    seq.n++
    seq.pending=null
    return true
  }
  const close = name => {
    for(const i of active[name].table) {
      if(--pool[i].refs===0) pool[i].slots=[null,null]
    }
    delete active[name]
  }
  const snapshot = (title,description) => {
    const requests=Object.entries(active).map(([name,s])=>({name,n:s.n,table:[...s.table],pending:s.pending}))
    const blocks=pool.map(({refs,slots},i)=>{
      const owners=requests.filter(s=>s.table.includes(i))
      if(owners.length!==refs) throw new Error('引用计数不符')
      const reads=owners.map(s=>{
        const positions=Array.from({length:s.n},(_,j)=>j).filter(j=>locate(s,j)[0]===i)
        return s.name+' 的位置 '+positions.join('、')
      })
      return {refs,slots:[...slots],reads}
    })
    const used=blocks.filter(b=>b.refs>0).length
    const valid=blocks.flatMap(b=>b.slots).filter(x=>x!==null).length
    history.push({title,description,requests,blocks,bytes:used*80,valid:valid*40})
  }

  active.A=empty()
  append('A','p0',2)
  append('A','p1')
  append('A','p2',0)
  snapshot('A 写入提示','先用块 2，再用块 0。块 0 的第二格还不能读。')
  active.B={...active.A,table:[...active.A.table]}
  for(const id of active.B.table) pool[id].refs++
  active.A.pending='x'
  active.B.pending='y'
  snapshot('分出 B','两张表暂时相同。选出了 x 和 y，还没有写入它们的 K/V。')
  append('A','x')
  active.A.pending='z'
  snapshot('A 写入 x','先把 p2 复制到块 1，再写 x。A 另选了 z，留待后面处理。')
  append('B','y')
  snapshot('B 写入 y','块 0 只剩 B 使用，可以直接写 y。两条请求仍共用块 2。')
  active.C=empty()
  append('C','c0')
  append('C','c1')
  snapshot('接入 C','C 拿走最后一个空闲块。A 再追加就要申请新块。')
  if(append('A','z')) throw new Error('池已满')
  snapshot('A 申请失败','没有空闲块。z 仍然待处理，A 的长度、块表和所有槽都不变。')
  close('A')
  snapshot('结束 A','停止续写，等使用完成再释放。块 1 空闲，块 2 还归 B 使用。')
  close('B')
  close('C')
  snapshot('结束 B 和 C','全部引用归零。四个块可重用，池本身仍有 320 字节的容量。')
  return history
}
