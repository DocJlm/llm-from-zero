<script setup>
import { computed, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'
import { withBase } from 'vitepress'
import { modes, gateLabels, validateIndex, frameUrl, fixed } from '../utils/star-surface.mjs'
const uid=useId(), data=ref(null), variant=ref('copy_back'), camera=ref(4), light=ref(3), mode=ref('render')
const loading=ref(true), error=ref(''), imageErrors=ref({}), ready=ref({}), retry=ref(0)
let alive=false, request=null
const selected=computed(()=>data.value?.variants.find(v=>v.id===variant.value))
const pictures=computed(()=>data.value&&selected.value?[{id:'reference',label:'正对照资产回读',item:data.value.variants[0]},{id:'selected',label:selected.value.label,item:selected.value}].map(v=>({...v,src:frameUrl(v.item,camera.value,light.value,mode.value)})):[])
const choice=computed(()=>`${variant.value}/${camera.value}/${light.value}/${mode.value}/${retry.value}`)
watch(choice,()=>{ready.value={};imageErrors.value={}})
async function loadData(){
 loading.value=true;error.value='';data.value=null;request?.abort();request=new AbortController()
 try{const response=await fetch(withBase('/labs/154-star-surface/interactive/index.json'),{signal:request.signal});if(!response.ok)throw Error('asset index');const value=validateIndex(await response.json());if(alive)data.value=value}
 catch(e){if(alive&&e.name!=='AbortError')error.value='这组资产资料暂时没有载入。可以重试，也可以继续阅读正文。'}
 finally{if(alive)loading.value=false}
}
function reset(){variant.value='copy_back';camera.value=4;light.value=3;mode.value='render'}
onMounted(()=>{alive=true;loadData()});onBeforeUnmount(()=>{alive=false;request?.abort()})
</script>
<template>
 <section class="branch-lab surface-evidence" data-surface-evidence :aria-labelledby="uid+'-title'">
  <header><span>01 / 转到背面，再换一盏灯</span><small>读取已有glTF资产的渲染 · 无模型运行</small></header>
  <h3 :id="uid+'-title'">文件能打开，里面的物体就正确吗</h3>
  <p>五份资产都由明确规则构造。它们来自同一厚牌与把手任务，分别保留正确答案或故意加入一种错误；不是神经模型生成结果。</p>
  <p v-if="loading" role="status">正在载入资产与分项评分……</p>
  <div v-if="error" role="alert"><p>{{error}}</p><button @click="loadData">重新载入资料</button></div>
  <template v-if="data&&selected">
   <div class="branch-controls">
    <label :for="uid+'-variant'">检查哪份资产<select :id="uid+'-variant'" v-model="variant" data-control="asset-variant"><option v-for="v in data.variants" :key="v.id" :value="v.id">{{v.label}}</option></select></label>
    <label :for="uid+'-camera'">从哪个方向看<select :id="uid+'-camera'" v-model.number="camera" data-control="asset-camera"><option v-for="v in data.cameras" :key="v.id" :value="v.id">{{v.label}}</option></select></label>
    <label :for="uid+'-mode'">显示什么<select :id="uid+'-mode'" v-model="mode" data-control="asset-mode"><option v-for="[id,label] in modes" :key="id" :value="id">{{label}}</option></select></label>
    <label :for="uid+'-light'">重新打光<select :id="uid+'-light'" v-model.number="light" :disabled="mode!=='render'" data-control="asset-light"><option v-for="v in data.lights" :key="v.id" :value="v.id">{{v.label}}</option></select></label>
   </div>
   <p class="branch-condition" data-value="asset-explanation">{{selected.explanation}}</p>
   <div class="asset-pictures" :data-selection="choice">
    <figure v-for="p in pictures" :key="p.id+'-'+choice" :aria-busy="!ready[p.id]&&!imageErrors[p.id]">
     <figcaption>{{p.label}}</figcaption><div class="asset-image-frame"><img :key="p.src+'-'+retry" :src="withBase(p.src)" :alt="`${p.label}，${data.cameras[camera].label}，${modes.find(x=>x[0]===mode)[1]}${mode==='render'?'，'+data.lights[light].label:''}`" width="64" height="64" :class="{pending:!ready[p.id]}" @load="ready[p.id]=true" @error="imageErrors[p.id]=true"><span v-if="!ready[p.id]&&!imageErrors[p.id]" role="status">图像载入中</span><span v-if="imageErrors[p.id]" role="alert">图像未载入</span></div>
    </figure>
   </div>
   <button v-if="Object.values(imageErrors).some(Boolean)" @click="retry++">重试当前图像</button>
   <p class="branch-note">从实际文件回读后，在固定10台相机、4盏新灯下渲染；每图原始64×64像素，放大便于观察。底色以sRGB显示，金属度/粗糙度用灰度示意，星标签用黄色标出。查看材质层时，换灯不会改变数值。</p>
   <div class="asset-verdict" aria-live="polite"><span>格式加载 <b class="passed">通过</b></span><span>全部内容条件 <b data-value="asset-joint" :class="{passed:selected.score.joint_success}">{{selected.score.joint_success?'通过':'未通过'}}</b></span></div>
   <dl class="asset-gates"><div v-for="([label,description],key) in gateLabels" :key="key"><dt>{{label}}<small>{{description}}</small></dt><dd :data-gate="key" :class="{passed:selected.score.gates[key]}">{{selected.score.gates[key]?'通过':'未通过'}}</dd></div></dl>
   <details><summary>展开完整资产的关键数值</summary><ul><li>体积IoU：{{fixed(selected.score.volume_iou)}}；未见轮廓IoU：{{fixed(selected.score.unseen_silhouette_iou)}}。</li><li>未见深度误差：{{fixed(selected.score.unseen_depth_mae)}}；最低视角覆盖：{{fixed(selected.score.view_coverage_min)}}。</li><li>正面星IoU：{{fixed(selected.score.front_star_iou)}}；背面星误报：{{fixed(selected.score.back_star_false_positive)}}。</li><li>底色/金属度/粗糙度误差：{{fixed(selected.score.materials.all.albedo_mae)}} / {{fixed(selected.score.materials.all.metal_mae)}} / {{fixed(selected.score.materials.all.rough_mae)}}。</li><li>归一化HDR误差：{{fixed(selected.score.HDR_normalized_MAE)}}；两输入灯下材质差：{{fixed(selected.score.input_light_pair.material_mae)}}。</li></ul></details>
   <p class="branch-note">这些判定来自完整几何查询、10相机与4灯评分，不随你挑选的单张图改变。这里的“正对照”也是导出回读的近似网格；评分真值是另存的解析规则，不能把它与短训练模型的0/4成绩混合。</p>
   <div class="branch-actions"><button @click="camera=0">看正面</button><button @click="camera=4;mode='star'">检查背面星标签</button><button @click="reset">恢复这页的起点</button></div>
  </template>
 </section>
</template>
<style scoped>
.surface-evidence{--good:#226b73;--fail:#a34e2b;border-top:3px solid var(--fail)}.dark .surface-evidence{--good:#8bd2d8;--fail:#f2b18a}.asset-pictures{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}.asset-pictures figure{margin:0;min-width:0}.asset-pictures figcaption{font-size:.85rem;font-weight:650;margin-bottom:.5rem;min-height:1.7em;overflow-wrap:anywhere}.asset-image-frame{background:#12181f;aspect-ratio:1;border-radius:6px;position:relative;display:flex;align-items:center;justify-content:center;overflow:hidden}.asset-image-frame img{display:block;width:100%;height:100%;object-fit:contain;image-rendering:pixelated;margin:0;border-radius:0}.asset-image-frame img.pending{visibility:hidden}.asset-image-frame span{position:absolute;color:#c7d5de;font-size:.83rem}.asset-verdict{display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap;border-top:1px solid var(--vp-c-divider);border-bottom:1px solid var(--vp-c-divider);padding:.8rem 0;margin:1rem 0;font-size:.85rem}.asset-verdict b{margin-left:.45rem;color:var(--fail)}.asset-gates{margin:1rem 0}.asset-gates>div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.8rem;align-items:center;padding:.65rem 0;border-bottom:1px solid var(--vp-c-divider)}.asset-gates dt{font-size:.9rem;font-weight:600}.asset-gates small{display:block;color:var(--vp-c-text-2);font-size:.76rem;font-weight:400;line-height:1.7;margin-top:.2rem}.asset-gates dd{margin:0;font-weight:650;font-size:.83rem;color:var(--fail)}.asset-verdict .passed,.asset-gates .passed{color:var(--good)}.surface-evidence details{font-size:.83rem}.surface-evidence summary{cursor:pointer;line-height:1.8}.surface-evidence li{overflow-wrap:anywhere}@media(max-width:550px){.asset-pictures{grid-template-columns:1fr}.asset-image-frame{max-width:320px;margin:auto}.asset-gates>div{gap:.4rem}}
</style>
