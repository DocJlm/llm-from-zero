// Focused production render for the notice section and the six pages linking to it.
// Do not upload the result. Only requests for tracked public assets use the local fallback.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync, writeFileSync, copyFileSync, mkdirSync, lstatSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve, relative, dirname, join, sep } from 'node:path'
import { planDownloads, redirectDownloads, waitForSitemap } from '../../scripts/stage-pages.mjs'

const root=fileURLToPath(new URL('../../',import.meta.url))
const [action,kind,dir,arg]=process.argv.slice(2)
const work=resolve(dir)
const selected=[
  "zh-cn/resources/index.md",
  "zh-cn/course/15-applications/delivering-a-debuggable-assistant.md",
  "zh-cn/course/16-multimodal/multimodal-evidence-assistant.md",
  "zh-cn/labs/multimodal-evidence-assistant.md",
  "zh-cn/labs/star-surface.md",
  "zh-cn/labs/doorway-world.md",
  "zh-cn/labs/reservation-translation.md"
]
const revision=process.argv[6]??'c4df0d0d236443a6a4e5a839ea8795685cf60f3d'
assert.match(revision,/^[0-9a-f]{40}$/)
const base='/llm-from-zero/'
const sha=data=>createHash('sha256').update(data).digest('hex')
const git=(...args)=>execFileSync('git',args,{cwd:root,maxBuffer:16<<20,encoding:'utf8'}).trimEnd()
const normalize=p=>p.split(sep).join('/')
const spec=JSON.parse(readFileSync(join(root,'scripts/pages-downloads.json')))
const {moves,excluded}=planDownloads("first-edition-rehearsal",spec)
const publicDir=resolve(root,"docs/public")
const driver=sha(readFileSync(new URL(import.meta.url)))
assert.ok(['normal','pages'].includes(kind))
const output=join(work,kind)
const stamp=join(work,'notice-'+kind+'.json')
const files=new Map(git('ls-tree','-rz',revision+':docs/public').split('\0').filter(Boolean).map(item=>{
  const [head,name]=item.split('\t')
  assert.match(head,/^100(644|755) blob [0-9a-f]{40}$/)
  return [name,head.split(' ')[2]]
}))

function verified(file) {
  const path=resolve(publicDir,file)
  assert.ok(files.has(file)&&path.startsWith(publicDir+sep)&&lstatSync(path).isFile())
  const bytes=readFileSync(path)
  assert.equal(createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),files.get(file))
  return bytes
}

async function compile() {
  assert.ok(!existsSync(output)&&!existsSync(stamp))
  const src=resolve(root,'docs')
  const before=git('diff','--name-only',revision,'--','docs','scripts','package.json','package-lock.json')
  assert.equal(before,'')
  const {build}=await import('vitepress')
  const other=new Set()
  const lookedUp=new Set()
  await build(src,{
    outDir:output,copyPublicDir:false,
    onAfterConfigResolve(cfg) {
      assert.equal(cfg.site.base,base)
      const pages=cfg.pages
      assert.equal(pages.length,555)
      cfg.pages=pages.filter(name=>selected.includes(name))
      assert.deepEqual([...cfg.pages].sort(),[...selected].sort())
      for(const p of pages)if(!selected.includes(p))other.add(p)
      // Treat only known, unmodified, out-of-scope Markdown pages as existing.
      cfg.ignoreDeadLinks=[(url,file)=>{
        const target=decodeURIComponent(url)
        const path=normalize(relative(src,resolve(target.startsWith('/')?src:dirname(file),target.replace(/^\//,''))))+'.md'
        if(!other.has(path)||!existsSync(join(src,path)))return false
        lookedUp.add(path)
        return true
      }]
      if(kind==='pages'){
        const setup=cfg.markdown.config
        cfg.markdown.config=async md=>{await setup(md);redirectDownloads(md,moves)}
      }
    }
  })
  await waitForSitemap(join(output,'sitemap.xml'))
  const notices={}
  for(const path of files.keys()){
    if(!(path.startsWith('notices/')||path==='labs/archive-checksums.txt'||path==='favicon.svg'))continue
    const dest=join(output,path)
    assert.ok(!existsSync(dest))
    const raw=verified(path)
    mkdirSync(dirname(dest),{recursive:true})
    copyFileSync(join(publicDir,path),dest)
    assert.ok(readFileSync(dest).equals(raw))
    notices[path]=sha(raw)
  }
  const html=Object.fromEntries(selected.map(p=>[p,sha(readFileSync(join(output,p.replace(/\.md$/,'.html'))))]))
  const result={commit:revision,driver,base,kind,html,notices,other:[...lookedUp].sort(),completeSite:false,deployable:false,uploaded:false}
  writeFileSync(stamp,JSON.stringify(result,null,2)+'\n')
  console.log(kind,selected.length,'article outputs,',lookedUp.size,'other article targets')
}

async function serve() {
  const port=Number(arg)
  assert.ok(Number.isInteger(port)&&port>1024&&port<65536)
  const info=JSON.parse(readFileSync(stamp))
  assert.equal(info.driver,driver)
  assert.equal(info.commit,revision)
  const {preview}=await import('vite')
  const mime={zip:'application/zip',txt:'text/plain; charset=utf-8',json:'application/json',
    png:'image/png',wav:'audio/wav',mp4:'video/mp4',svg:'image/svg+xml'}
  const server=await preview({
    configFile:join(root,'preview.config.mjs'),build:{outDir:output},
    preview:{host:'127.0.0.1',port,strictPort:true},
    plugins:[{name:'notice-downloads',enforce:'pre',configurePreviewServer(server){
      server.middlewares.use((req,res,next)=>{
        const pathname=req.url.split('?')[0]
        if(!['GET','HEAD'].includes(req.method)||!pathname.startsWith(base+'labs/'))return next()
        const key=pathname.slice(base.length)
        if(!files.has(key)||Object.hasOwn(info.notices,key)||(kind==='pages'&&excluded.has(key)))return next()
        const data=verified(key)
        res.writeHead(200,{'Content-Length':data.length,'Content-Type':mime[key.split('.').pop()]??'application/octet-stream'})
        res.end(req.method==='GET'?data:undefined)
      })
    }}]
  })
  server.printUrls()
}

if(action==='build')await compile()
else if(action==='serve')await serve()
else throw new Error('expected build or serve')
