// Compare the same runtime with two pinned Unicode boundary test suites.
import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here=fileURLToPath(new URL('.',import.meta.url))
const scratch=resolve(here,'../../.references/unicode-15.0-text')
const segmenter=new Intl.Segmenter('und',{granularity:'grapheme'})
const segments=text=>Array.from(segmenter.segment(text),entry=>entry.segment)
const points=text=>Array.from(text,c=>c.codePointAt(0).toString(16).toUpperCase().padStart(4,'0'))
const files=[
  ['15.0.0','GraphemeBreakTest.txt','0d2080d0def294a4b7660801cc03ddfe5866ff300c789c2cc1b50fd7802b2d97','29071dba22c72c27783a73016afb8ffaeb025866740791f9c2d0b55cc45a3470'],
  ['17.0.0','17.0.0-GraphemeBreakTest.txt','e2d134d2c52919bace503ebb6a551c1855fe1a1faec18478c78fff254a1793ec','2cb2bb9455cda83e8481541ecf5b6dfda66a3bb89efa3fa7c5297eccf607b72b']
]
async function pinned(name,sha) {
  const raw=await readFile(resolve(scratch,name))
  if (createHash('sha256').update(raw).digest('hex')!==sha) throw Error(name)
  return raw.toString('utf8').split(/\r?\n/)
}
const suites=[]
for (const [version,name,sha,emojiSha] of files) {
  const lines=await pinned(name,sha)
  let cases=0
  const mismatches=[]
  for (const [i,line] of lines.entries()) {
    const pattern=line.split('#')[0].trim()
    if (!pattern) continue
    const expected=pattern.split('÷').map(x=>x.trim()).filter(Boolean).map(cluster=>
      String.fromCodePoint(...cluster.split(/\s+/).filter(s=>s!=='×').map(s=>parseInt(s,16))))
    const got=segments(expected.join(''))
    cases++
    if (JSON.stringify(got)!==JSON.stringify(expected)) mismatches.push({line:i+1,expected:expected.map(points),got:got.map(points)})
  }
  const props=await pinned(version+'-emoji-data.txt',emojiSha)
  const scissorRanges=props.map(line=>line.split('#')[0].trim()).filter(Boolean).filter(row=>{
    const [range,prop]=row.split(';').map(s=>s.trim())
    if (prop!=='Extended_Pictographic') return false
    const [a,b=a]=range.split('..').map(x=>parseInt(x,16))
    return a<=0x2701 && 0x2701<=b
  })
  const base='https://www.unicode.org/Public/'+version+'/ucd/'
  suites.push({version,file:base+'auxiliary/GraphemeBreakTest.txt',sha,cases,mismatches,
    emoji_file:base+'emoji/emoji-data.txt',emoji_sha256:emojiSha,scissorRanges})
}
const examples=['é','e\u0301','👩‍💻','🇨🇳','𠀀','\u2701\u200d\u2701'].map(text=>({
  points:points(text),utf8_bytes:Buffer.byteLength(text),graphemes:segments(text).map(points)
}))
const report={node:process.version,icu:process.versions.icu,unicode:process.versions.unicode,suites,examples}
await writeFile(resolve(here,'part05-graphemes.json'),JSON.stringify(report,null,2)+'\n')
console.log(suites.map(r=>[r.version,r.cases,r.mismatches.length,r.scissorRanges]))
