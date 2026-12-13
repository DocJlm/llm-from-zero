// Local review only. Selected files are served from the verified checkout. Never deploy these folders.
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { constants, copyFileSync, existsSync, lstatSync, mkdirSync, readFileSync,
         realpathSync, readdirSync, writeFileSync } from 'node:fs'
import { join, resolve, relative, dirname, isAbsolute, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { planDownloads, redirectDownloads, verifyFile, waitForSitemap } from '../../scripts/stage-pages.mjs'

const root = fileURLToPath(new URL('../../',import.meta.url))
const source = join(root,'docs/public')
const tag = 'first-edition-rehearsal'
const base = '/llm-from-zero/'
const [action,kind,directory,argument] = process.argv.slice(2)
const check = (ok,m) => { if (!ok) throw new Error(m) }
check(['normal','pages'].includes(kind) && directory,'expected normal or pages and a fresh local work directory')
const work = resolve(directory)
const outDir = join(work,kind)
const stamp = join(work,kind+'-preview.json')
const git = (...args) => execFileSync('git',args,{cwd:root,encoding:'utf8',maxBuffer:8<<20}).trimEnd()
const read = path => JSON.parse(readFileSync(path,'utf8'))
const sha = bytes => createHash('sha256').update(bytes).digest('hex')
const spec = read(join(root,'scripts/pages-downloads.json'))
const {moves,excluded} = planDownloads(tag,spec)

// Avoid thousands of extra writes in local review builds. Keep media needing byte ranges physical.
const mime = {png:'image/png',json:'application/json',txt:'text/plain; charset=utf-8',zip:'application/zip'}
const lazy = path => path.startsWith('labs/') && /\.(png|json|txt)$/.test(path)
const localRoot = process.env.LOCALAPPDATA && resolve(process.env.LOCALAPPDATA,'llm-from-zero','previews')

function files() {
  const result = new Map()
  for (const line of git('ls-tree','-rz','HEAD:docs/public').split('\0').filter(Boolean)) {
    const [entry,path] = line.split('\t')
    check(/^100(644|755) blob [a-f0-9]{40}$/.test(entry),'unexpected git entry')
    check(path && !path.includes('\\') && !isAbsolute(path) && !path.split('/').includes('..'),'invalid path')
    result.set(path,entry.split(' ')[2])
  }
  return result
}

function fetchFile(path,hash) {
  const file = join(source,path)
  const stat = lstatSync(file)
  check(stat.isFile() && realpathSync(file)===file,'unexpected asset: '+path)
  const bytes = readFileSync(file)
  const actual = createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex')
  check(actual===hash,'changed asset: '+path)
  return bytes
}

function list(dir) {
  let bytes=0,files=0
  for(const entry of readdirSync(dir,{withFileTypes:true})) {
    const file = join(dir,entry.name)
    if (entry.isDirectory()) {
      const sub = list(file)
      bytes+=sub.bytes
      files+=sub.files
    } else {
      check(entry.isFile(),file)
      bytes+=lstatSync(file).size
      files++
    }
  }
  return {files,bytes}
}

async function compile() {
  const commit = git('rev-parse','HEAD')
  check(commit===argument,'wrong commit')
  const inputs=['docs','scripts','labs','package.json','package-lock.json','preview.config.mjs']
  function clean() {
    check(git('rev-parse','HEAD')===commit && !git('diff','--name-only',commit,'--',...inputs)
      && !git('ls-files','--others','--exclude-standard','--',...inputs),'uncommitted build inputs')
  }
  clean()
  check(!existsSync(stamp) && !existsSync(outDir),'choose a new directory')
  const rel = relative(resolve(root),work)
  const inTmp = rel && !isAbsolute(rel) && rel.startsWith('tmp'+sep)
  const inCache = localRoot && dirname(work)===localRoot && /^[a-z0-9-]+$/.test(relative(localRoot,work))
  check(inTmp || inCache,'use a dedicated child of ignored tmp/ or a project preview cache directory')
  mkdirSync(work,{recursive:true})
  check(realpathSync(work)===work,'unexpected directory alias')
  mkdirSync(outDir)
  const {build} = await import('vitepress')
  await build(join(root,'docs'),{
    outDir,copyPublicDir:false,
    onAfterConfigResolve(config) {
      check(config.site.base===base,'wrong site base')
      if (kind==='pages') {
        const configure = config.markdown.config
        config.markdown.config = async md => {
          await configure(md)
          redirectDownloads(md,moves)
        }
      }
    }
  })
  await waitForSitemap(join(outDir,'sitemap.xml'))
  const recorded = files()
  const virtual = []
  let copied = 0
  for(const [path,hash] of recorded) {
    const dest = join(outDir,path)
    check(!existsSync(dest),'public asset collision: '+path)
    if (kind==='pages' && excluded.has(path)) continue
    if (lazy(path)) {
      const file = join(source,path)
      const stat = lstatSync(file)
      check(stat.isFile() && realpathSync(file)===file,'unexpected asset: '+path)
      virtual.push({path,git:hash,bytes:stat.size})
      continue
    }
    const bytes = fetchFile(path,hash)
    if (path.endsWith('.zip') && bytes.length >= (1<<20)) {
      virtual.push({path,git:hash,bytes:bytes.length,sha256:sha(bytes)})
    } else {
      mkdirSync(dirname(dest),{recursive:true})
      copyFileSync(join(source,path),dest,constants.COPYFILE_EXCL)
      check(readFileSync(dest).equals(bytes),'copy mismatch: '+path)
      copied++
    }
  }
  for (const item of [...spec.release,...spec.history]) verifyFile(fetchFile(item.path,recorded.get(item.path)),item)
  const tree = list(outDir)
  const bytes = tree.bytes+virtual.reduce((n,item)=>n+item.bytes,0)
  if (kind==='pages') check(bytes<=1_000_000_000,'review site too large')
  clean()
  const receipt = {commit,kind,tag:kind==='pages'?tag:null,deployable:false,uploaded:false,
    driver:sha(readFileSync(fileURLToPath(import.meta.url))),tree,copied,virtual,
    logical:{files:tree.files+virtual.length,bytes},checkedFiles:recorded.size,
    deferredChecks:virtual.filter(e=>!e.sha256).length,publicTree:git('rev-parse',commit+':docs/public')}
  writeFileSync(stamp,JSON.stringify(receipt,null,2)+'\n',{flag:'wx'})
  console.log({commit,kind,tree,copied,virtual:virtual.length,bytes})
}

async function serve() {
  const port = Number(argument)
  check(Number.isInteger(port) && port>1024 && port<65536,'expected a local port')
  const receipt = read(stamp)
  check(receipt.kind===kind && !receipt.deployable && !receipt.uploaded,'unexpected build')
  const allowed = files()
  const routes = new Map()
  for (const entry of receipt.virtual) {
    check(allowed.get(entry.path)===entry.git && (lazy(entry.path) ||
          (entry.path.endsWith('.zip') && /^[0-9a-f]{64}$/.test(entry.sha256))) &&
          !(kind==='pages' && excluded.has(entry.path)),'unavailable asset: '+entry.path)
    routes.set(base+entry.path,entry)
  }
  const {preview} = await import('vite')
  const server = await preview({
    configFile:join(root,'preview.config.mjs'),build:{outDir},
    preview:{host:'127.0.0.1',port,strictPort:true},
    plugins:[{name:'local-book-large-zip',enforce:'pre',configurePreviewServer(server) {
      server.middlewares.use((req,res,next)=>{
        if (req.method!=='GET' && req.method!=='HEAD') return next()
        const entry = routes.get(req.url.split('?')[0])
        if (!entry) return next()
        try {
          const data = fetchFile(entry.path,entry.git)
          check(data.length===entry.bytes && (lazy(entry.path) || sha(data)===entry.sha256),'changed asset')
          res.writeHead(200,{'Content-Type':mime[entry.path.split('.').pop()],'Content-Length':data.length,
                             'Cache-Control':'no-store'})
          res.end(req.method==='HEAD'?undefined:data)
        } catch {
          res.writeHead(409,{'Content-Type':'text/plain'})
          res.end('This local preview no longer has the reviewed asset.')
        }
      })
    }}]
  })
  server.printUrls()
}

if (action==='build') await compile()
else if (action==='serve') await serve()
else throw new Error('expected build or serve')
