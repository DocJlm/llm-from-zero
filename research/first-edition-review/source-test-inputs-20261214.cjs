// Only observe repository-relative read paths in the existing Node suite.
// Candidate tests run without this preload. No file contents or external paths are logged.
const fs = require('node:fs')
const path = require('node:path')
const {fileURLToPath} = require('node:url')
const {syncBuiltinESMExports} = require('node:module')
const {randomUUID} = require('node:crypto')
const root = process.cwd()
const store = path.resolve(process.env.BOOK_TEST_INPUTS)
if (store===root||store.startsWith(root+path.sep)) throw new Error('Use a scratch directory outside the project')
const paths = new Set()
function record(candidate) {
  if (candidate instanceof URL && candidate.protocol==='file:') candidate=fileURLToPath(candidate)
  if (typeof candidate !== 'string') return
  const name = path.relative(root,path.resolve(candidate)).split(path.sep).join('/')
  if (name.startsWith('../')||path.isAbsolute(name)||name.includes('node_modules/')) return
  if (/^(?:labs|research|output|licenses)\//.test(name)) paths.add(name)
}
function observe(host, key) {
  const original = host[key]
  host[key] = function (file, ...args) {
    record(file)
    return Reflect.apply(original,this,[file,...args])
  }
}
for (const key of ['readFileSync','openSync','createReadStream','readFile','existsSync','statSync','readdirSync']) observe(fs,key)
for (const key of ['readFile','open','stat','readdir']) observe(fs.promises,key)
syncBuiltinESMExports()
process.once('exit',()=>{
  if (paths.size) fs.writeFileSync(path.join(store,randomUUID()+'.json'),JSON.stringify([...paths].sort()),{flag:'wx'})
})
