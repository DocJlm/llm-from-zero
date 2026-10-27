<script setup>
import {computed,onMounted,onBeforeUnmount,ref,useId,watch} from 'vue'
import {withBase} from 'vitepress'
import {validateDoorway,pairedBranch,fixedDraw,worldNumber,worldFrame} from '../utils/doorway-world.mjs'
const uid=useId(),data=ref(null),loading=ref(true),error=ref(''),camera=ref('C0'),percent=ref(50),draw=ref(7),saved=ref(fixedDraw(50,7)),ready=ref({}),bad=ref({}),retry=ref(0)
let alive=false,request
const numbers=computed(()=>pairedBranch(percent.value)),draft=computed(()=>fixedDraw(percent.value,draw.value))
const changed=computed(()=>percent.value!==saved.value.percent||draw.value!==saved.value.index)
const selection=computed(()=>`${camera.value}/${saved.value.branch}/${retry.value}`)
const pictures=computed(()=>data.value?data.value.truths.map(t=>({id:`truth${t.branch}`,label:`候选房间${t.branch===0?'A：空墙':'B：有书架'}`,src:worldFrame(t,camera.value)})):[])
const currentCamera=computed(()=>data.value?.views.find(v=>v.id===camera.value))
const pointX=x=>20+(x+3)*200/6,pointY=z=>20-z*22
watch(selection,()=>{ready.value={};bad.value={}})
async function loadData(){
 loading.value=true;error.value='';request?.abort();request=new AbortController()
 try{const r=await fetch(withBase('/labs/155-doorway-world/interactive/index.json'),{signal:request.signal});if(!r.ok)throw Error('index');const value=validateDoorway(await r.json());if(alive)data.value=value}
 catch(e){if(alive&&e.name!=='AbortError')error.value='观测资料没有载入，可以重试；下面的正文仍可继续阅读。'}
 finally{if(alive)loading.value=false}
}
function reset(){camera.value='C0';percent.value=50;draw.value=7;saved.value=fixedDraw(50,7)}
onMounted(()=>{alive=true;loadData()});onBeforeUnmount(()=>{alive=false;request?.abort()})
</script>
<template>
 <section class="branch-lab hidden-branch" data-hidden-branch :aria-labelledby="uid+'-title'">
  <header><span>01 / 门后可能有两个答案</span><small>原创解析房间 · 手动概率算例</small></header>
  <h3 :id="uid+'-title'">同一张入口图，能证明门后有书架吗</h3>
  <p>这两个房间的隔板、墙色和相机相同，只改变隔板后有没有书架。图片来自已保存的解析真值，切换视角不会运行模型。</p>
  <p v-if="loading" role="status">正在载入成对观测……</p>
  <div v-if="error" role="alert"><p>{{error}}</p><button @click="loadData">重新载入观测</button></div>
  <template v-if="data">
   <div class="branch-controls"><label :for="uid+'-camera'">移到哪个观察位置<select :id="uid+'-camera'" v-model="camera" data-control="hidden-camera"><option v-for="v in data.views" :key="v.id" :value="v.id">{{v.label}}</option></select></label></div>
   <div class="branch-actions"><button @click="camera='C0'">站回入口 C0</button><button @click="camera='C1'">补看侧面 C1</button></div>
   <p class="branch-condition" aria-live="polite" data-value="hidden-evidence">{{camera==='C0'?'两张入口图逐像素相同：这份输入没有提供区分书架的证据。':camera==='C1'?'侧面显露书架：新增观测能区分这两个已知候选。':'这是未作为条件提供的保留视角，用来检查预测；不能偷偷补进单图输入。'}}</p>
   <div class="door-pictures"><figure v-for="p in pictures" :key="p.id+'-'+selection"><figcaption>{{p.label}}</figcaption><div class="door-image"><img class="no-viewer" :class="{pending:!ready[p.id]}" :src="withBase(p.src)" :alt="`${p.label}，${currentCamera.label}`" width="96" height="64" @load="ready[p.id]=true" @error="bad[p.id]=true"><span v-if="bad[p.id]" role="alert">图像未载入</span><span v-else-if="!ready[p.id]" role="status">载入图像</span></div></figure></div>
   <details class="camera-map"><summary>查看观察位置示意</summary><svg viewBox="0 0 240 190" role="img" :aria-label="`${currentCamera.label}的俯视位置；隔板挡在入口与可选书架之间`"><rect x="20" y="20" width="200" height="132" class="map-room"/><rect :x="pointX(data.panel[0]-data.panel[1])" :y="pointY(data.panel[2]+.1)" :width="data.panel[1]*200/3" height="4.4" class="map-panel"/><rect :x="pointX(-.5)" :y="pointY(-4.5)" :width="100/3" height="8.8" class="map-shelf"/><line :x1="pointX(currentCamera.position[0])" :y1="pointY(currentCamera.position[2])" x2="120" :y2="pointY(-4.7)" class="map-sight"/><circle :cx="pointX(currentCamera.position[0])" :cy="pointY(currentCamera.position[2])" r="5" class="map-camera"/><text x="120" y="13" text-anchor="middle">入口</text><text x="120" y="171" text-anchor="middle">可选书架在隔板后方</text></svg><p class="branch-note">俯视位置示意，细线表示朝向，不是完整视野边界。相机原始位置为({{currentCamera.position.map(v=>worldNumber(v,1)).join(', ')}})米。</p></details>
   <div class="probability-exercise">
    <h4>只考入口图：把同一预测交给两份真值</h4>
    <p>这批房间两种分支各占一半。下面的p由你手动设置；即使正在查看侧面，这个算例仍然只讨论原来的入口输入。</p>
    <label :for="uid+'-p'">你给“有书架”的概率 <strong data-value="hidden-p">{{percent}}%</strong></label><input :id="uid+'-p'" v-model.number="percent" data-control="hidden-probability" type="range" min="0" max="100" step="1">
    <dl class="probability-numbers" aria-live="polite"><div><dt>成对Brier</dt><dd data-value="hidden-brier">{{worldNumber(numbers.brier)}}</dd></div><div><dt>成对BCE</dt><dd data-value="hidden-bce">{{worldNumber(numbers.bce)}}</dd></div><div><dt>确定性分类正确率</dt><dd data-value="hidden-accuracy">50%</dd></div></dl>
    <p class="branch-note">两份相反答案共用同一个p。p=50%时，Brier为0.25、BCE为ln2；完全押注一边会使另一边的未截断BCE趋于无穷。分类一律选同一边，所以仍是50%。这些是理论算数，不是模型测试成绩。</p>
   </div>
   <div class="saved-world">
    <div><h4>把一次假设保存下来，再移动相机</h4><label :for="uid+'-draw'">固定公共取点<select :id="uid+'-draw'" v-model.number="draw" data-control="hidden-draw"><option v-for="i in 16" :key="i" :value="i-1">索引{{i-1}} · u={{worldNumber((i-.5)/16,5)}}</option></select></label><p>若u&lt;p就选书架。当前设置会选<strong data-value="hidden-draft">{{draft.branch?'有书架':'空墙'}}</strong>。</p><button data-action="save-world" @click="saved=fixedDraw(percent,draw)">锁定这次假设</button><p class="branch-note" data-value="hidden-frozen">{{changed?'设置已变，已保存的世界仍不变；按按钮才重新选择。':'移动视角只读取同一份已保存场景，不重新抽取分支。'}}</p></div>
    <figure :key="'saved-'+selection"><figcaption>已保存：<strong data-value="hidden-saved">{{saved.branch?'有书架':'空墙'}}</strong> · p={{saved.percent}}% / 索引{{saved.index}}</figcaption><div class="door-image"><img class="no-viewer" :class="{pending:!ready.saved}" :src="withBase(worldFrame(data.truths[saved.branch],camera))" :alt="`已保存的${saved.branch?'书架':'空墙'}假设，${currentCamera.label}；解析候选，不是网络输出`" width="96" height="64" @load="ready.saved=true" @error="bad.saved=true"><span v-if="bad.saved" role="alert">图像未载入</span><span v-else-if="!ready.saved" role="status">载入图像</span></div></figure>
   </div>
   <button v-if="Object.values(bad).some(Boolean)" @click="retry++">重试当前图片</button>
   <p class="branch-note">保存后每次回访都一样，只能说明这份假设稳定；它仍可能不是实际房间。这里用两个解析候选演示取点规则，没有运行或展示HY-World权重。</p>
   <button @click="reset">恢复入口与50%起点</button>
  </template>
 </section>
</template>
<style scoped>
.hidden-branch{border-top:3px solid #267b80}.door-pictures,.saved-world{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}.door-pictures figure,.saved-world figure{margin:0;min-width:0}.door-pictures figcaption,.saved-world figcaption{font-size:.83rem;line-height:1.8;margin:.4rem 0;overflow-wrap:anywhere}.door-image{position:relative;aspect-ratio:1.5;background:#12181f;display:flex;align-items:center;justify-content:center;overflow:hidden;border-radius:6px}.door-image img{width:100%;height:100%;margin:0;object-fit:contain;image-rendering:pixelated}.door-image img.pending{visibility:hidden}.door-image span{position:absolute;font-size:.85rem;color:#d7e4eb}.camera-map{font-size:.85rem;margin:1rem 0}.camera-map summary{cursor:pointer}.camera-map svg{display:block;width:min(100%,280px);margin:1rem auto}.map-room{fill:var(--vp-c-bg);stroke:var(--vp-c-text-2);stroke-width:2}.map-panel{fill:#b66a42}.map-shelf{fill:#3378a6}.map-camera{fill:#d4742e;stroke:var(--vp-c-bg);stroke-width:2}.map-sight{stroke:var(--vp-c-text-2);stroke-dasharray:3 3}.camera-map text{font-size:10px;fill:var(--vp-c-text-2)}.probability-exercise{border-top:1px solid var(--vp-c-divider);margin-top:1.2rem;padding-top:.3rem}.probability-exercise label{display:flex;justify-content:space-between;gap:.5rem;flex-wrap:wrap;font-size:.9rem}.probability-exercise input{width:100%;accent-color:#267b80;min-height:36px}.probability-numbers{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.6rem;margin:1rem 0}.probability-numbers>div{padding:.8rem .5rem;border-bottom:2px solid var(--vp-c-divider)}.probability-numbers dt{font-size:.76rem;line-height:1.6;color:var(--vp-c-text-2)}.probability-numbers dd{margin:.4rem 0 0;font-size:1.1rem;font-weight:650;font-variant-numeric:tabular-nums}.saved-world{margin:1rem 0;align-items:center;border-top:1px solid var(--vp-c-divider);padding-top:.5rem}.saved-world h4,.probability-exercise h4{margin:1rem 0;font-size:1rem}.saved-world select{display:block;width:100%;padding:.6rem;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}.saved-world label{font-size:.83rem}.saved-world p{font-size:.88rem}.dark .hidden-branch{border-color:#75bec3}@media(max-width:550px){.door-pictures,.saved-world{grid-template-columns:1fr}.probability-numbers{grid-template-columns:1fr}.probability-numbers>div{display:flex;justify-content:space-between;align-items:center;gap:.5rem}.probability-numbers dd{margin:0}.door-image{max-width:360px;width:100%;margin:auto}}
</style>
