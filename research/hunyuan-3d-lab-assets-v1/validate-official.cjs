const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../..'),lab=path.join(root,'labs/154-star-surface');
const validator=require(path.join(root,'.references/hunyuan-3d-lab-assets-v1/validator/package'));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
async function validate(file,name,negative=false){
  const folder=path.dirname(file),bytes=fs.readFileSync(file),loaded=[];
  const data=negative?JSON.parse(bytes):null;
  if(negative)data.accessors[0].byteOffset=1;
  const input=negative?Buffer.from(JSON.stringify(data)):bytes;
  const result=await validator.validateBytes(new Uint8Array(input),{uri:name,format:'gltf',maxIssues:1000,writeTimestamp:false,
    externalResourceFunction:async uri=>{
      const full=path.resolve(folder,decodeURIComponent(uri));const rel=path.relative(folder,full);
      if(rel.startsWith('..')||path.isAbsolute(rel)||/^[a-z]+:/i.test(uri))throw Error('External resource escapes asset');
      const data=fs.readFileSync(full);loaded.push({path:path.relative(root,full).replaceAll('\\','/'),bytes:data.length,sha256:sha(data)});return new Uint8Array(data);
    }});
  fs.writeFileSync(path.join(__dirname,name+'.validator.json'),JSON.stringify(result,null,2)+'\n');
  if(negative?result.issues.numErrors===0:result.issues.numErrors!==0)throw Error(name+' unexpected validator errors '+result.issues.numErrors);
  return {name,source:path.relative(root,file).replaceAll('\\','/'),input_sha256:sha(input),intentional_unaligned_mutation:negative,
    errors:result.issues.numErrors,warnings:result.issues.numWarnings,infos:result.issues.numInfos,resources:loaded};
}
(async()=>{
  const rows=[];
  for(const name of ['oracle','copy_back','thin_slab','gray','baked_lighting'])for(const light of ['L0','L1']){
    rows.push(await validate(path.join(lab,'results/asset-controls-v1',name,light,'asset.gltf'),name+'-'+light));
  }
  for(const name of ['constant','multiple'])rows.push(await validate(path.join(lab,'results/assets-mechanics-v1',name,'asset.gltf'),'fixture-'+name));
  rows.push(await validate(path.join(lab,'results/assets-mechanics-v1/constant/asset.gltf'),'intentional-unaligned',true));
  const result={passed:true,validator_version:validator.version(),source:'official Khronos npm package with checked registry integrity',
    valid_assets:12,intentional_negative_assets:1,ignoredIssues:[],onlyIssues:null,severityOverrides:null,rows};
  fs.writeFileSync(path.join(__dirname,'official-validation.json'),JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify({passed:true,version:validator.version(),rows:rows.map(x=>({name:x.name,errors:x.errors,warnings:x.warnings,infos:x.infos}))}));
})().catch(e=>{console.error(e);process.exitCode=1});
