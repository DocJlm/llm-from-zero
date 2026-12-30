import {test} from 'node:test'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
const raw=path=>readFileSync(new URL('../'+path,import.meta.url))
const run=JSON.parse(raw('research/reading/optimizer-order-20261230.json'))
const lesson=raw('docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md').toString()
const close=(a,b,tol=1e-14)=>assert.ok(Math.abs(a-b)<tol, a+' vs '+b)

test('第 409 课的两个衰减次序对应已核实现和八组 CPU 输入',()=>{
  assert.equal(run.driver,createHash('sha256').update(raw('research/reading/optimizer-order-20261230.py')).digest('hex'))
  assert.ok(lesson.includes('https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment2-systems/src/cs336_basics/optimizer.py#L55-L84'))
  assert.ok(lesson.includes('0.930') && lesson.includes('0.931') && lesson.includes('1.029'))
  assert.equal(run.probe.length,8)
  for(const g of [1e-8,-1e-8,0,null]) for(const decay of [0,.2]){
    const row=run.probe.find(x=>x.gradient===g && x.decay===decay)
    if(g===null){
      assert.deepEqual([row.before,row.afterMatched,row.afterSameInput,row.moments],[1,1,1,null])
      continue
    }
    const movement=Math.sign(g)*.05
    const retain=1-.1*decay
    close(row.before,retain-movement)
    close(row.afterMatched,retain*(1-movement))
    close(row.afterSameInput,retain*(1-Math.sign(g)*.1/11))
    close(row.difference,.1*decay*movement)
    close(row.moments[0],.1*g,1e-22)
    close(row.moments[1],.01*g*g,1e-30)
  }
})

test('Notebook 使用更新前的损失，三次更新的预测能用分数复算',()=>{
  const c=run.cells
  assert.deepEqual(Object.keys(c),['2','4','6','8','10','12','14','16'])
  close(c[4].crossEntropy,(Math.log1p(Math.exp(-1.5))+Math.log1p(Math.exp(-1.1)))/2,5e-8)
  close(c[4].mse,1.5)
  assert.deepEqual(c[8].reference.losses,['83/3'])
  for(const [step,count] of [[8,1],[14,3],[16,3]]){
    const y=c[step].predicted
    const n=count===1?3:4
    assert.equal(y.length,n)
    let slope=0,bias=0
    const eta=count === 1 ? .1 : .05
    for(let t=0;t<count;t++){
      let dw=0,db=0
      for(let x=1;x<=n;x++){
        const diff=slope*x+bias-(2*x+1)
        dw+=diff*x
        db+=diff
      }
      slope-=2*eta*dw/n
      bias-=2*eta*db/n
    }
    y.forEach((v,i)=>close(v,slope*(i+1)+bias,1e-6))
  }
})

test('预热参数和结束步号不能混为一谈',()=>{
  const {rates,coincidentBoundaries}=run.rates
  assert.equal(rates.length,25)
  close(rates[0],0)
  close(rates[7],1)
  close(rates[14],.55)
  for(const v of rates.slice(21))close(v,.1)
  assert.deepEqual(coincidentBoundaries,['ZeroDivisionError','ZeroDivisionError'])
})
