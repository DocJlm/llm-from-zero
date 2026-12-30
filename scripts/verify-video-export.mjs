// Check a frozen export without rebuilding it, importing upstream code or loading any model.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const project = new URL('../',import.meta.url)
export function readVideoSource(path) {
  try { return readFileSync(new URL(path,project)) }
  catch (error) {
    // This saved run can be deliberately absent from the sparse author checkout.
    if (error.code !== 'ENOENT' || path !== 'labs/107-video-time-evidence/results/first-run-v1/results.json') throw error
    const git = args => execFileSync('git',args,{cwd:project})
    if (git(['ls-files','-t','--',path]).toString().trim() !== 'S ' + path) throw error
    return git(['cat-file','blob',':'+path])
  }
}
const read = readVideoSource
const hash = data => createHash('sha256').update(data).digest('hex')
export const configPath = '.references/multimodal-video/qwen3vl-contract-v1/model/config.json'
const model = 'Qwen/Qwen3-VL-2B-Instruct'
const revision = '89644892e4d85e24eaac8bacfd4f463576704203'
const url = 'https://huggingface.co/'+model+'/resolve/'+revision+'/config.json'
const receipt = 'research/video-interaction-source-v1.json'
const evidence = 'research/manifests/multimodal-video-qwen3vl-contract-v1.json'

function check(raw,record) {
  assert.equal(raw.length,record.bytes,record.path+' byte count')
  assert.equal(hash(raw),record.sha256,record.path+' SHA-256')
}

export function verifyVideoExport({load=read, requireOriginal=false}={}) {
  const original = load(receipt)
  assert.equal(hash(original),'e3dfb94267dd5d668b5dba88ff0653b56450eced90cb32f2a20a7eef6a0abf85','unexpected export receipt')
  const {sources,script,output} = JSON.parse(original)
  const raw = load(output.path)
  check(raw,output)
  check(load(script.path),script)
  const data = JSON.parse(raw)
  assert.deepEqual(data.sources,sources)
  assert.equal(sources.length,10)
  assert.equal(new Set(sources.map(r=>r.path)).size,10)
  const local = sources.filter(r=>r.path!==configPath)
  assert.equal(local.length,9)
  for (const item of local) check(load(item.path),item)
  const contract = JSON.parse(load(evidence))
  assert.equal(contract.revision,revision)
  assert.equal(contract.model,model)
  const matches = contract.files.filter(row=>row.path===configPath)
  assert.equal(matches.length,1)
  const entry = matches[0]
  assert.equal(entry.url,url)
  const {path,bytes,sha256} = entry
  assert.deepEqual({path,bytes,sha256},sources.find(r=>r.path===configPath))
  assert.equal(entry.git_blob_verified,'0cd8c646eb55794594b14fefcd1d3acea5cc000f')
  const result = {localFiles:local.length,sourceIdentities:sources.length,configBytesVerified:false,revision,sha256}
  let buffer
  try {
    buffer = load(configPath)
  } catch (error) {
    if (error.code!=='ENOENT' || requireOriginal) throw error
    return result
  }
  check(buffer,entry)
  const gitHash = createHash('sha1').update('blob '+bytes+'\0').update(buffer).digest('hex')
  assert.equal(gitHash,entry.git_blob_verified)
  const source = JSON.parse(buffer)
  const pick = (obj,fields)=>Object.fromEntries(fields.map(key=>[key,obj[key]]))
  assert.deepEqual(data.model_config,{
    text:pick(source.text_config,['num_hidden_layers','num_key_value_heads','head_dim','max_position_embeddings']),
    vision:pick(source.vision_config,['patch_size','temporal_patch_size','spatial_merge_size'])
  })
  return {...result,configBytesVerified:true,fields:7}
}

async function fetchConfig() {
  const signal=AbortSignal.timeout(30000)
  const response=await fetch(url,{signal})
  if (!response.ok || new URL(response.url).protocol!=='https:') throw new Error('Config request failed, status '+response.status)
  const chunks=[]
  let total=0
  for await (const chunk of response.body) {
    total+=chunk.byteLength
    if (total>1505) throw new Error('Unexpected configuration length')
    chunks.push(chunk)
  }
  return Buffer.concat(chunks)
}

if (process.argv[1] && fileURLToPath(import.meta.url)===resolve(process.argv[1])) {
  const args=process.argv.slice(2)
  if (args.length>1 || (args.length && args[0]!=='--fetch')) throw new Error('Usage: node scripts/verify-video-export.mjs [--fetch]')
  const fetched = args.length ? await fetchConfig() : null
  const result = verifyVideoExport({requireOriginal:true,
    load:path=>path===configPath && fetched!==null ? fetched : read(path)})
  console.log(JSON.stringify({...result,origin:fetched!==null?'https':'local'}))
}
