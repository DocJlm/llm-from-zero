import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
import {deferInterFontPreload} from '../../docs/.vitepress/font-preload.mjs'
const root='docs/.vitepress/dist',files=[]
function walk(dir){for(const item of fs.readdirSync(dir,{withFileTypes:true})){const file=path.join(dir,item.name);if(item.isDirectory())walk(file);else if(file.endsWith('.html'))files.push(file)}}walk(root)
assert.ok(files.length>=289)
const before=fs.readFileSync('research/glmv-formal-v1/model-built-before-font-fix.html','utf8')
assert.notEqual(deferInterFontPreload(before),before)
let modulePreloads=0,stylesheets=0
for(const file of files){const html=fs.readFileSync(file,'utf8');assert.equal(deferInterFontPreload(html),html,file)
 assert.ok(!/<link[^>]+rel="preload"[^>]+inter-roman-latin\./.test(html),file)
 modulePreloads+=(html.match(/rel="modulepreload"/g)||[]).length
 stylesheets+=(html.match(/rel="[^"\n]*\bstylesheet\b[^"\n]*"/g)||[]).length
}
assert.ok(stylesheets >= files.length, 'stylesheet rel tokens must be counted');
const styleFiles=fs.readdirSync(root+'/assets').filter(n=>/^style\..*\.css$/.test(n));assert.equal(styleFiles.length,1)
assert.ok(before.includes('/assets/'+styleFiles[0]),'font delivery must not change the built stylesheet asset')
const css=fs.readFileSync(root+'/assets/'+styleFiles[0],'utf8');assert.ok(css.includes('font-family:Inter'));assert.ok(css.includes('inter-roman-latin.'))
const fonts=fs.readdirSync(root+'/assets').filter(n=>/^inter-roman-latin\..*\.woff2$/.test(n));assert.equal(fonts.length,1)
const result={passed:true,html_files:files.length,remaining_inter_preload_links:0,module_preloads_preserved:modulePreloads,stylesheets_preserved:stylesheets,
 css_file:styleFiles[0],css_sha256:crypto.createHash('sha256').update(css).digest('hex'),font_file:fonts[0],font_css_and_payload_retained:true,stylesheet_asset_same_as_before:true,
 scope:'all generated HTML plus retained font CSS/payload; browser load and layout checked separately'}
fs.writeFileSync('research/glmv-formal-v1/font-build-check-v2.json',JSON.stringify(result,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(result))
