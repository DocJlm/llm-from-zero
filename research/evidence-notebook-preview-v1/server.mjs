import fs from 'node:fs'
import http from 'node:http'
import {fileURLToPath} from 'node:url'
import {createServer} from 'vite'
import {createSSRApp} from 'vue'
import {renderToString} from '@vue/server-renderer'
const dir=fileURLToPath(new URL('.',import.meta.url)),stop=new URL('./server.stop',import.meta.url),runtime=new URL('./server-runtime.json',import.meta.url)
if(fs.existsSync(runtime)||fs.existsSync(stop))throw new Error('Use a new preview run directory or preserve old runtime before restarting')
const vite=await createServer({configFile:fileURLToPath(new URL('./vite.config.mjs',import.meta.url)),server:{middlewareMode:true},appType:'custom'})
const server=http.createServer((req,res)=>vite.middlewares(req,res,async()=>{
  if(req.url!=='/'){res.writeHead(404);res.end();return}
  try{const {default:App}=await vite.ssrLoadModule('/App.vue');const body=await renderToString(createSSRApp(App));const html=await vite.transformIndexHtml('/',fs.readFileSync(new URL('./index.html',import.meta.url),'utf8').replace('<!--ssr-outlet-->',body));res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'});res.end(html)}
  catch(error){vite.ssrFixStacktrace(error);res.writeHead(500);res.end(String(error.stack));console.error(error)}
}))
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve))
const origin='http://127.0.0.1:'+server.address().port
fs.writeFileSync(runtime,JSON.stringify({origin,pid:process.pid,scope:'local component SSR/hydration preview, not main site build'},null,2)+'\n');console.log(origin)
let closing=false
async function close(){if(closing)return;closing=true;clearInterval(timer);await new Promise(resolve=>server.close(resolve));await vite.close()}
const timer=setInterval(()=>{if(fs.existsSync(stop))close()},500)
process.once('SIGINT',close);process.once('SIGTERM',close)
