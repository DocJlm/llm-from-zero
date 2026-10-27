import fs from 'node:fs'
import assert from 'node:assert/strict'
import { cameraPoint, reconstructionScenario, binnedPoseAuc } from '../../docs/.vitepress/theme/utils/seed-spatial.mjs'
const root='research/seed-spatial-formal-v1/'
const data=JSON.parse(fs.readFileSync('labs/155-doorway-world/seed-spatial-v1/reference-run/mechanisms.json','utf8'))
const group=name=>data.checks.find(x=>x.name===name)
function compare(actual,expected,label){
 if(typeof expected==='number'){assert.equal(typeof actual,'number',label);assert(Math.abs(actual-expected)<=1e-8+Math.abs(expected)*1e-9,label)}
 else if(Array.isArray(expected)){assert.equal(actual.length,expected.length,label);expected.forEach((x,i)=>compare(actual[i],x,label+'.'+i))}
 else if(expected&&typeof expected==='object'){for(const k of Object.keys(expected))compare(actual[k],expected[k],label+'.'+k)}
 else assert.equal(actual,expected,label)
}
let cameras=0,metrics=0,aucs=0
for(const row of group('camera_reference_grid').cases)for(const convention of ['c2w','w2c']){compare(cameraPoint({...row.input,convention}),row.expected,'camera');cameras++}
for(const row of group('reconstruction_reference_grid').cases){compare(reconstructionScenario(row.input).metrics,row.expected,'metric');metrics++}
for(const row of group('binned_auc_reference_grid').cases){compare(binnedPoseAuc(row.input.rotation,row.input.translation,row.input.threshold),row.expected,'auc');aucs++}
const out={passed:true,camera_convention_cases:cameras,reconstruction_cases:metrics,AUC_cases:aucs,companion_groups:data.groups,published_numeric_cells:data.numeric_cells,independent_Python_JS_arithmetic:true}
fs.writeFileSync(root+'reference-check.json',JSON.stringify(out,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(out))
