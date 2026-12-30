// Production builds still use actual ZIP files. In a sparse author checkout only,
// obtain the sizes of explicitly omitted archives from the indexed Git objects.
import { execFileSync } from 'node:child_process'
import { existsSync, statSync } from 'node:fs'
import { buildDownloadIndex } from '../../docs/.vitepress/theme/data/lab-downloads.data.js'
import { buildMediaIndex } from '../../docs/.vitepress/theme/data/media-index.data.js'
import { skippedInputs, readInput } from './sparse-inputs.mjs'
import assert from 'node:assert/strict'

const root='docs/public/'
const assets=skippedInputs([root],file=>/\.(png|svg|wav|flac|mp4|rgb|f32)$/i.test(file))
const mediaBytes = new Map([...assets].map(([path,bytes])=>[path.slice(root.length),bytes]))
const example='labs/first-four-labs/first-four-labs.zip'
const first=skippedInputs([root+example],name=>name===root+example)
const sizes=new Map()
if (existsSync('.git')) {
  const git=(args,input)=>execFileSync('git',['--no-replace-objects',...args],{
    input,encoding:'utf8',maxBuffer:8<<20,env:{...process.env,GIT_NO_LAZY_FETCH:'1',GIT_ALLOW_PROTOCOL:'file'}
  })
  const list=git(['ls-files','--stage','-t','-z','--',root+'labs']).split('\0')
  const missing=list.map(row=>/^S 100644 ([a-f0-9]{40}) 0\tdocs\/public\/(labs\/.+\.zip)$/.exec(row))
    .filter(item=>item&&!existsSync(root+item[2]))
  if(missing.length){
    const info=git(['cat-file','--batch-check'],missing.map(item=>item[1]+'\n').join('')).trim().split(/\r?\n/)
    assert.equal(info.length,missing.length)
    for(const [index,[,oid,file]] of missing.entries()){
      const [id,type,bytes]=info[index].split(' ')
      assert.equal(id,oid)
      assert.equal(type,'blob')
      assert.match(bytes,/^[1-9]\d*$/)
      assert.ok(!sizes.has(file))
      sizes.set(file,Number(bytes))
    }
  }
}
export const packs=buildDownloadIndex(path=>sizes.get(path)??statSync(root+path).size)
export const media=buildMediaIndex(mediaBytes)
export const data=name=>Buffer.from(readInput(root+name,name===example?first:assets))
export const omitted={archives:sizes.size,media:assets.size}
