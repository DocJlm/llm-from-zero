export const variantIds=['positive0','positive1','wrong_absent','wrong_present','triple_scale','black_opaque','empty_asset','M_dual0','M_dual1']
export const gateLabels={seen_rgb:'已见RGB',novel_rgb:'未见RGB',novel_Z:'未见Z深度',valid_coverage:'真值像素覆盖',geometry:'目标几何',hidden_branch:'隐藏分支',collision_boxes:'碰撞盒',collision_mesh:'三角网格碰撞',representations_agree:'两份几何相符'}
const prefix='/labs/155-doorway-world/interactive/images/'
export function validateDoorway(data){
 if(data?.version!=='doorway-public-v1'||data.source_kind!=='one_diagnostic_pair_with_separate_analytic_controls_and_model_predictions'||data.layout_pairs!==1||JSON.stringify(data.size)!=='[96,64]')throw Error('evidence identity')
 const views=['C0','C1',...Array.from({length:12},(_,i)=>`N${String(i).padStart(2,'0')}`)]
 if(JSON.stringify(data.views?.map(v=>v.id))!==JSON.stringify(views)||data.truths?.length!==2||data.variants?.length!==9)throw Error('evidence coverage')
 function frames(row){for(const id of views){const p=row.frames?.[id];if(typeof p!=='string'||!p.startsWith(prefix)||!p.endsWith('.png')||p.includes('..'))throw Error('image path')}}
 data.truths.forEach((t,i)=>{if(t.branch!==i)throw Error('truth identity');frames(t)})
 data.variants.forEach((v,i)=>{
  if(v.id!==variantIds[i]||![0,1].includes(v.truth_branch)||v.source_kind!==(i<7?'analytic_control':'diagnostic_model'))throw Error('variant identity')
  const s=v.score;if(s.status!=='scored'||s.world!==data.truths[v.truth_branch].world||s.observation_mode!=='dual')throw Error('score identity')
  if(Object.keys(gateLabels).some(k=>typeof s.gates?.[k]!=='boolean')||s.joint_success!==Object.values(s.gates).every(Boolean))throw Error('gate consistency')
  if(s.images?.views?.length!==14||s.revisit_max_difference?.C0!==0||s.revisit_max_difference?.C1!==0)throw Error('stored readback scope')
  frames(v)
 })
 return data
}
export function pairedBranch(percent){
 if(!Number.isFinite(percent)||percent<0||percent>100)throw Error('probability')
 const p=percent/100
 return {p,brier:(p*p+(1-p)*(1-p))/2,bce:p===0||p===1?Infinity:-(Math.log(p)+Math.log1p(-p))/2,argmax:p>.5?1:0,accuracy:.5}
}
export function fixedDraw(percent,index){
 const {p}=pairedBranch(percent)
 if(!Number.isInteger(index)||index<0||index>15)throw Error('draw index')
 const uniform=(index+.5)/16
 return {percent,index,uniform,branch:Number(uniform<p)}
}
export const worldNumber=(x,digits=4)=>x===null||x===undefined?'未提供':x===Infinity?'∞':Number.isFinite(x)?x.toFixed(digits):'无有效数值'
export function worldFrame(item,id){if(!['C0','C1',...Array.from({length:12},(_,i)=>`N${String(i).padStart(2,'0')}`)].includes(id)||!item.frames?.[id])throw Error('camera');return item.frames[id]}
