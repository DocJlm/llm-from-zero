// Only inspect status-code tables. Reading records separately identify fully read files.
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import MarkdownIt from 'markdown-it'

const manifest = JSON.parse(readFileSync('research/manifests/datawhalechina--easy-vibe.json', 'utf8'))
const parser = new MarkdownIt({ html: false })
const rows = []
for (const item of manifest.files.filter(f => /^docs\/[^/]+\/appendix\/1-computer-fundamentals\/computer-networks\.md$/.test(f.path))) {
  const raw = readFileSync('.references/datawhalechina/easy-vibe/' + item.path)
  const blob = createHash('sha1').update('blob ' + raw.length + '\0').update(raw).digest('hex')
  assert.equal(blob, item.blob_sha)
  const lines = raw.toString('utf8').split(/\r?\n/)
  const start = lines.findIndex(line => /^\|\s*\**200\b/.test(line)) - 2
  assert.ok(start > 0, item.path)
  const end = lines.findIndex((line, i) => i > start && !line.startsWith('|'))
  const table = lines.slice(start, end)
  const tokens = parser.parse(table.join('\n'), {})
  const codes = table.slice(2).map(line => line.split('|')[1].replace(/\*/g,'').trim())
  const rendered = tokens.filter(t=>t.type==='table_open').length
  const bodyRows = tokens.filter(t=>t.type==='tr_open').length - rendered
  assert.equal(bodyRows, rendered ? codes.length : 0)
  const linesFor = Object.fromEntries(['502','503','504'].map(code =>
    [code, codes.includes(code) ? start + 3 + codes.indexOf(code) : null]))
  rows.push({ locale:item.path.split('/')[1], blob, header:start+1, rendered, bodyRows, codes, linesFor })
}
assert.equal(rows.length,10)
const scope = '仅核查固定源文件内状态码表的行、列解析及编号。不能据此登记全文阅读、翻译正确或站点构建成功。'
const rfc = ['15.6.3','15.6.4','15.6.5'].map(s=>'https://www.rfc-editor.org/rfc/rfc9110.html#section-'+s)
writeFileSync(new URL('./easy-vibe-network-followup-20261209.json',import.meta.url),
  JSON.stringify({commit:manifest.commit,scope,rfc,rows},null,2)+'\n')
console.log(rows.map(r=>[r.locale,r.bodyRows,r.linesFor]))
