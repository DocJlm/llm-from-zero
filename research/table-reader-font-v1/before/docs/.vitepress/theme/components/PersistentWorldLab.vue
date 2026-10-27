<script setup>
import {computed,onMounted,onBeforeUnmount,ref,useId,watch} from 'vue'
import {withBase} from 'vitepress'
import {validateDoorway,gateLabels,worldNumber,worldFrame} from '../utils/doorway-world.mjs'
const uid=useId(),data=ref(null),loading=ref(true),error=ref(''),variant=ref('wrong_absent'),camera=ref('C0'),ready=ref({}),bad=ref({}),retry=ref(0),history=ref(['C0'])
let alive=false,request
const selected=computed(()=>data.value?.variants.find(v=>v.id===variant.value)),choice=computed(()=>`${variant.value}/${camera.value}/${retry.value}`)
const current=computed(()=>selected.value?.score.images.views.find(v=>v.id===camera.value))
const pictures=computed(()=>data.value&&selected.value?[{id:'truth',label:`独立真值：${selected.value.truth_branch?'有书架':'空墙'}`,src:worldFrame(data.value.truths[selected.value.truth_branch],camera.value)},{id:'asset',label:'从这份PLY重新渲染',src:worldFrame(selected.value,camera.value)}]:[])
watch(choice,()=>{ready.value={};bad.value={}})
function visit(id){camera.value=id;history.value=[...history.value,id].slice(-8)}
function reset(){variant.value='wrong_absent';camera.value='C0';history.value=['C0']}
async function loadData(){
 loading.value=true;error.value='';request?.abort();request=new AbortController()
 try{const r=await fetch(withBase('/labs/155-doorway-world/interactive/index.json'),{signal:request.signal});if(!r.ok)throw Error('index');const value=validateDoorway(await r.json());if(alive)data.value=value}
 catch(e){if(alive&&e.name!=='AbortError')error.value='资产评分资料没有载入，可以重试或继续阅读正文。'}
 finally{if(alive)loading.value=false}
}
onMounted(()=>{alive=true;loadData()});onBeforeUnmount(()=>{alive=false;request?.abort()})
</script>
<template>
 <section class="branch-lab persistent-world" data-persistent-world :aria-labelledby="uid+'-title'">
  <header><span>02 / 稳定地回到一个错误房间</span><small>实际PLY回读图像与既有评分</small></header>
  <h3 :id="uid+'-title'">回来还是同一幅图，就算做对了吗</h3>
  <p>选一份保存下来的场景，走到侧面再回入口。左边是独立解析真值，右边是从实际三角网格回读的画面；两条计算路径分开。</p>
  <p v-if="loading" role="status">正在载入资产评分……</p>
  <div v-if="error" role="alert"><p>{{error}}</p><button @click="loadData">重新载入资产</button></div>
  <template v-if="data&&selected">
   <div class="branch-controls"><label :for="uid+'-variant'">检查哪份场景<select :id="uid+'-variant'" v-model="variant" data-control="world-variant"><option v-for="v in data.variants" :key="v.id" :value="v.id">{{v.label}}</option></select></label><label :for="uid+'-camera'">查看哪个位置<select :id="uid+'-camera'" v-model="camera" data-control="world-camera" @change="visit(camera)"><option v-for="v in data.views" :key="v.id" :value="v.id">{{v.label}}</option></select></label></div>
   <p class="world-origin" data-value="world-origin">{{selected.source_kind==='diagnostic_model'?'真实短训练模型输出 · 一个测试布局对':'解析规则对照 · 不属于模型训练成绩'}}</p>
   <p class="branch-condition" data-value="world-explanation">{{selected.explanation}}</p>
   <div class="world-pictures"><figure v-for="p in pictures" :key="p.id+'-'+choice"><figcaption>{{p.label}}</figcaption><div class="world-image"><img class="no-viewer" :class="{pending:!ready[p.id]}" :src="withBase(p.src)" :alt="`${selected.label}对比，${p.label}，${data.views.find(v=>v.id===camera).label}`" width="96" height="64" @load="ready[p.id]=true" @error="bad[p.id]=true"><span v-if="bad[p.id]" role="alert">图像未载入</span><span v-else-if="!ready[p.id]" role="status">载入图像</span></div></figure></div>
   <button v-if="Object.values(bad).some(Boolean)" @click="retry++">重试资产图片</button>
   <div class="branch-actions"><button @click="visit('C1')">去侧面 C1</button><button @click="visit('C0')">回到入口 C0</button></div>
   <p class="world-history">本页查看顺序：<span data-value="world-history">{{history.join(' → ')}}</span></p>
   <div class="world-verdict" aria-live="polite"><div><span>实际重复渲染最大差</span><strong data-value="world-revisit">{{worldNumber(Math.max(...Object.values(selected.score.revisit_max_difference)),0)}}</strong></div><div><span>完整双图资产联合门</span><strong data-value="world-joint" :class="{passed:selected.score.joint_success}">{{selected.score.joint_success?'通过':'未通过'}}</strong></div></div>
   <p class="branch-note">回访差来自离线实际重渲染C1、C0的记录；这页切换的是已存图片，不会重新运行模型。零回访差也可能来自同一个稳定错误。</p>
   <dl class="world-numbers"><div><dt>当前视图RGB MAE</dt><dd data-value="world-current-rgb">{{worldNumber(current.all.rgb_MAE)}}</dd></div><div><dt>12未见视图Z MAE</dt><dd data-value="world-novel-depth">{{worldNumber(selected.score.images.summary.novel.Z_MAE_m)}}米</dd></div><div><dt>目标物几何F1</dt><dd data-value="world-f1">{{worldNumber(selected.score.geometry_targets.F1)}}</dd></div><div><dt>未见有效像素覆盖</dt><dd data-value="world-coverage">{{worldNumber(selected.score.images.summary.novel.valid_coverage*100,1)}}%</dd></div></dl>
   <details><summary>查看共同通过门与碰撞结果</summary><dl class="world-gates"><div v-for="(label,key) in gateLabels" :key="key"><dt>{{label}}</dt><dd :data-gate="key" :class="{passed:selected.score.gates[key]}">{{selected.score.gates[key]?'通过':'未通过'}}</dd></div></dl><p>64条固定球路径，碰撞盒漏碰/误碰：{{selected.score.collision.boxes.false_negative}} / {{selected.score.collision.boxes.false_positive}}；实际三角网格漏碰/误碰：{{selected.score.collision.mesh.false_negative}} / {{selected.score.collision.mesh.false_positive}}。</p></details>
   <p class="branch-note">完整门使用所有约定视图、目标物表面和固定路径，不因你选中一张好图而改变。固定墙另列；空输出仍保留分母，缺命中分别罚RGB 1、Z 10米。M的两项输出仅为短诊断，联合成绩0/2，不代表完整训练效果。</p>
   <button @click="reset">恢复漏书架的入口例子</button>
  </template>
 </section>
</template>
<style scoped>
.persistent-world{--world-good:#226b73;--world-fail:#a34e2b;border-top:3px solid var(--world-fail)}.dark .persistent-world{--world-good:#8bd2d8;--world-fail:#f2b18a}.world-origin{font-size:.8rem!important;font-weight:650;letter-spacing:.03em;color:var(--world-fail)}.world-pictures{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}.world-pictures figure{min-width:0;margin:0}.world-pictures figcaption{font-size:.84rem;line-height:1.8;margin:.4rem 0;overflow-wrap:anywhere}.world-image{aspect-ratio:1.5;background:#12181f;position:relative;display:flex;align-items:center;justify-content:center;border-radius:6px;overflow:hidden}.world-image img{width:100%;height:100%;margin:0;object-fit:contain;image-rendering:pixelated}.world-image img.pending{visibility:hidden}.world-image span{position:absolute;color:#d7e4eb;font-size:.85rem}.world-history{font-size:.8rem!important;overflow-wrap:anywhere;color:var(--vp-c-text-2)}.world-verdict{display:grid;grid-template-columns:1fr 1fr;gap:1rem;border-block:1px solid var(--vp-c-divider);padding:1rem 0;margin:1rem 0}.world-verdict span{display:block;font-size:.8rem}.world-verdict strong{display:block;margin-top:.35rem;font-size:1.25rem;color:var(--world-fail)}.world-verdict strong.passed,.world-gates .passed{color:var(--world-good)}.world-numbers{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;margin:1rem 0}.world-numbers div{border-bottom:1px solid var(--vp-c-divider);padding:.5rem 0}.world-numbers dt{font-size:.8rem;color:var(--vp-c-text-2)}.world-numbers dd{margin:.3rem 0 0;font-weight:650;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.world-gates>div{display:flex;justify-content:space-between;gap:1rem;font-size:.85rem;padding:.5rem 0;border-bottom:1px solid var(--vp-c-divider)}.world-gates dd{margin:0;color:var(--world-fail);font-weight:600}.persistent-world details{font-size:.85rem}.persistent-world summary{cursor:pointer;line-height:1.8}@media(max-width:550px){.world-pictures,.world-verdict,.world-numbers{grid-template-columns:1fr}.world-verdict>div{display:flex;justify-content:space-between;align-items:center;gap:.8rem}.world-verdict strong{margin:0;font-size:1rem}.world-image{max-width:360px;width:100%;margin:auto}}
</style>
