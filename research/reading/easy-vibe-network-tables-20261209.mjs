// Inspect two inline tables from pinned local Markdown. No Vue execution or network calls.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync} from 'node:fs'
import MarkdownIt from 'markdown-it'
const manifest=JSON.parse(readFileSync('research/manifests/datawhalechina--easy-vibe.json','utf8'))
const parser=new MarkdownIt({html:false})
const rows=[]
for(const [locale,title] of [['vi-vn','| Ma |'],['zh-tw','| 狀態碼 |']]){
  const path='docs/'+locale+'/appendix/1-computer-fundamentals/computer-networks.md'
  const base=readFileSync('.references/datawhalechina/easy-vibe/'+path)
  const hash=createHash('sha1').update('blob '+base.length+'\0').update(base).digest('hex')
  assert.equal(hash,manifest.files.find(f=>f.path===path).blob_sha)
  const lines=base.toString('utf8').split(/\r?\n/)
  const start=lines.findIndex(x=>x.startsWith(title))
  assert.ok(start>0)
  const table=lines.slice(start,lines.findIndex((x,i)=>i>start&&!x.startsWith('|')))
  const columns=s=>s.trim().split('|').length-2
  const count=lines=>parser.parse(lines.join('\n'),{}).filter(t=>t.type==='table_open').length
  const normalized=table.map((l,i)=>i===1?'|'+' --- |'.repeat(columns(table[0])):l)
  const result={locale,path,blob:hash,start:start+1,header:columns(table[0]),delimiter:columns(table[1]),
    original_tables:count(table),tables_with_matching_delimiter:count(normalized)}
  assert.equal(result.original_tables,locale==='vi-vn'?0:1)
  assert.equal(result.tables_with_matching_delimiter,1)
  rows.push(result)
}
const result={commit:manifest.commit,rows,scope:'Isolated status tables parsed with project markdown-it only. No upstream site build or component execution.',
  references:['https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.3',
              'https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.5',
              'https://www.rfc-editor.org/rfc/rfc9110.html#section-17.11',
              'https://www.rfc-editor.org/rfc/rfc9114.html#section-1']}
writeFileSync(new URL('./easy-vibe-network-tables-20261209.json',import.meta.url),JSON.stringify(result,null,2)+'\n')
console.log(rows)
