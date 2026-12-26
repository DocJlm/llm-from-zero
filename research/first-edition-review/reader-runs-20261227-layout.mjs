// Local VitePress, loading the current checkout. All dependency caches go into this review's workspace.
import { createServer, resolveConfig } from 'vitepress'
import { join, resolve } from 'node:path'
import { writeFileSync } from 'node:fs'

const root=resolve('docs'), work=resolve(process.argv[2])
const config=await resolveConfig(root)
config.cacheDir=join(work,'cache')
const app=await createServer(root,{host:'127.0.0.1',port:4418,strictPort:true,watch:null},undefined,config)
try{
  await app.listen()
  writeFileSync(join(work,'ready'),config.site.base)
  await new Promise(done=>{process.stdin.once('data',done);process.stdin.once('end',done);process.stdin.resume()})
}finally{
  await app.close()
  process.stdin.pause()
}
