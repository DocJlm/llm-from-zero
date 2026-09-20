// Deterministic raster previews of source SVG figures, using existing bundled sharp.
const fs=require('fs');
const path=require('path');
const crypto=require('crypto');
const sharp=require('C:/Users/___________/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp');
const root=path.resolve(__dirname,'..');
const source=JSON.parse(fs.readFileSync(path.join(root,'research/manifests/onpolicy-engineering-figures.json'),'utf8'));
(async()=>{
 const records=[];
 for(const item of source.figures){
  if(!item.path.endsWith('.svg'))continue;
  const dest=item.path.replace(/\.svg$/,'.preview.png');
  const output=path.join(root,dest);
  if(fs.existsSync(output))throw Error(`Refusing overwrite ${dest}`);
  const bytes=await sharp(path.join(root,item.path),{density:180}).resize({width:1800}).png().toBuffer();
  fs.writeFileSync(output,bytes,{flag:'wx'});
  records.push({source_path:item.path,source_sha256:item.sha256,path:dest,bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')});
 }
 const out=path.join(root,'research/manifests/onpolicy-engineering-renders.json');
 fs.writeFileSync(out,JSON.stringify({schema:'onpolicy-figure-render-v1',method:'SVG rasterized via existing sharp/librsvg; source bytes unchanged; not chart digitization',sharp_versions:sharp.versions,records},null,2)+'\n',{flag:'wx'});
 console.log(JSON.stringify({previews:records.length}));
})().catch(e=>{console.error(e);process.exitCode=1;});
