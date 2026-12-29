import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {rankColumns,depths} from '../docs/.vitepress/theme/utils/text-image-ranks.mjs'

const sample=JSON.parse(readFileSync(new URL('../research/first-edition-review/part16-vision-record/alignment.json',import.meta.url),'utf8'))

test('按句命中与按配对找回分别统计',()=>{
  for(const [model,expected] of [['clip',[[5,5],[6,9],[6,12]]],['siglip',[[6,6],[6,12],[6,12]]]]){
    for(const [i,k] of depths.entries()){
      const r=rankColumns(sample,model,k)
      assert.deepEqual([r.hits,r.covered],expected[i])
      assert.equal(r.total,12)
      r.rows.forEach((row,j)=>{
        assert.equal(row.total,2)
        assert.deepEqual(row.top.map(v=>v.id),sample.models[model].text_ranks[j].slice(0,k))
      })
    }
  }
})
test('红圆的首位反例，图轴与分数同步换序仍保留原排名',()=>{
  const original=rankColumns(sample,'clip',4)
  assert.deepEqual(original.rows[0].top.slice(0,3).map(r=>r.positive),[false,true,true])
  const permuted=structuredClone(sample)
  permuted.images.reverse()
  permuted.models.clip.scores.reverse()
  assert.deepEqual(rankColumns(permuted,'clip',4),original)
  assert.throws(()=>rankColumns(sample,'clip',0))
  permuted.models.clip.scores[0].pop()
  assert.throws(()=>rankColumns(permuted,'clip',1))
})
