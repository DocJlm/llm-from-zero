<script setup>
import {ref,computed,useId,watch} from 'vue'
import {kvStorage,bytesLabel,KV_PRESETS,TOKEN_COUNTS} from '../utils/expert-cache.mjs'
const uid=useId(),preset=ref('small'),share=ref(2),tokens=ref(256),batch=ref(1),bytes=ref(4),storage=ref('shared'),norm=ref('shared')
const shares=computed(()=>[1,2,4].filter(n=>n<=KV_PRESETS[preset.value].layers))
watch(preset,()=>{if(!shares.value.includes(share.value))share.value=2},{flush:'sync'})
const result=computed(()=>kvStorage({preset:preset.value,share:share.value,tokens:tokens.value,batch:batch.value,bytes:bytes.value,storage:storage.value,norm:norm.value}))
const large=()=>{preset.value='large';share.value=2;tokens.value=262144;batch.value=1;bytes.value=2;storage.value='shared';norm.value='shared'}
const reset=()=>{preset.value='small';share.value=2;tokens.value=256;batch.value=1;bytes.value=4;storage.value='shared';norm.value='shared'}
</script>
<template>
 <section class="branch-lab kv-storage" data-kv-storage :aria-labelledby="uid+'-title'">
  <header><span>02 / 来源、变换与存储</span><small>公式估算 · 不是显存实测</small></header>
  <h3 :id="uid+'-title'">共用一个来源，就能只存一份吗？</h3>
  <div class="branch-controls">
   <label :for="uid+'-preset'">模型形状<select :id="uid+'-preset'" v-model="preset" data-control="preset"><option v-for="(p,key) in KV_PRESETS" :key="key" :value="key">{{p.name}}</option></select></label>
   <label :for="uid+'-share'">每几层共用来源<select :id="uid+'-share'" v-model.number="share" data-control="share"><option v-for="n in shares" :key="n" :value="n">{{n}} 层</option></select></label>
   <label :for="uid+'-tokens'">历史词元数<select :id="uid+'-tokens'" v-model.number="tokens" data-control="tokens"><option v-for="n in TOKEN_COUNTS" :key="n" :value="n">{{n.toLocaleString()}}</option></select></label>
   <label :for="uid+'-batch'">同时处理的序列<select :id="uid+'-batch'" v-model.number="batch" data-control="batch"><option :value="1">1 条</option><option :value="2">2 条</option></select></label>
   <label :for="uid+'-bytes'">每个数的存储<select :id="uid+'-bytes'" v-model.number="bytes" data-control="bytes"><option :value="4">FP32：4字节</option><option :value="2">BF16：2字节</option></select></label>
   <label :for="uid+'-norm'">键归一化参数<select :id="uid+'-norm'" v-model="norm" data-control="norm"><option value="shared">同组共享，位置变换也相同</option><option value="layer">逐层独立，可能不同</option></select></label>
   <label class="kv-store-control" :for="uid+'-storage'">实际保存方式<select :id="uid+'-storage'" v-model="storage" data-control="storage"><option value="shared">每个来源组只存一份</option><option value="duplicate">每层各存一份</option></select></label>
  </div>
  <div class="kv-layers" aria-label="前八层以内的来源映射"><div v-for="(owner,i) in result.owners.slice(0,8)" :key="i"><span>层{{i+1}}</span><b>来源{{owner+1}}</b><small>{{norm==='shared'?'同组归一化':'层'+(i+1)+'归一化'}}</small></div></div>
  <p class="kv-caption">{{result.layers}}层 / {{result.q}}查询头 / {{result.kv}}KV头 / 每头{{result.d}}维；来源组数 <b data-value="groups">{{result.groups}}</b>。{{result.layers>8?'图中仅展开前8层，其余按相同间隔分组。':'最后不足一组仍需要保存一组。'}}</p>
  <div class="kv-results" aria-live="polite">
   <div class="kv-selected"><span>当前方式可保证等价的缓存估算</span><strong data-value="selectedBytes" :data-number="result.selectedBytes===null?'unknown':result.selectedBytes">{{result.selectedBytes===null?'不能保证直接合并':bytesLabel(result.selectedBytes)}}</strong><p>{{result.selectedBytes===null?'同源K经过不同归一化后可以不同。先核等价变换，不能为省内存直接共用最终K。':storage==='duplicate'?'逐层保存不要求各层最终K相等。这里计算K/V字节，不含权重和工作区。':'在组内键归一化、位置变换与数值一致的约定下，只保存每组一份。'}}</p></div>
   <dl><div><dt>每查询头一份的MHA基线</dt><dd data-value="mhaBytes" :data-number="result.mhaBytes">{{bytesLabel(result.mhaBytes)}}</dd></div><div><dt>GQA，逐层各存一份</dt><dd data-value="layerBytes" :data-number="result.layerBytes">{{bytesLabel(result.layerBytes)}}</dd></div><div><dt>GQA＋按来源组存的理想值</dt><dd data-value="groupBytes" :data-number="result.groupBytes">{{bytesLabel(result.groupBytes)}}</dd></div></dl>
   <p class="kv-caption">理想组存储相对GQA节省{{(result.savedVsGQA*100).toFixed(2)}}%，相对MHA节省{{(result.savedVsMHA*100).toFixed(2)}}%。基线不同，百分比也不同。</p>
  </div>
  <p class="branch-note">这是可改形状的算式，不会分配这些张量。小模型选择262144只是外推资源，不表示Lab145支持该长度；其默认上下文为256。Large报告形状也不代表发布代码已经按来源组物理去重。</p>
  <div class="branch-actions"><button type="button" @click="large">查看400、40、20GiB的条件</button><button type="button" @click="reset">恢复四层教学形状</button></div>
 </section>
</template>
<style scoped>
.kv-storage{--kv-ink:#254e73;--kv-warn:#8e4b14;border-top:3px solid var(--kv-ink)}.dark .kv-storage{--kv-ink:#a5cce9;--kv-warn:#f3bd8b}.kv-store-control{grid-column:1/-1}.kv-layers{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.4rem;margin:1rem 0}.kv-layers>div{border:1px solid var(--vp-c-divider);border-bottom:3px solid var(--kv-ink);background:var(--vp-c-bg);text-align:center;padding:.45rem .15rem;min-width:0}.kv-layers span,.kv-layers b,.kv-layers small{display:block;font-size:.73rem;line-height:1.8}.kv-layers b{color:var(--kv-ink)}.kv-layers small,.kv-caption{font-size:.78rem;color:var(--vp-c-text-2)}.kv-selected{background:var(--vp-c-bg);border-left:3px solid var(--kv-ink);padding:.8rem;margin:1rem 0}.kv-selected>span{display:block;font-size:.78rem}.kv-selected strong{display:block;font-size:1.35rem;line-height:1.7;color:var(--kv-ink);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.kv-selected p{font-size:.8rem;line-height:1.8;margin:.4rem 0 0}.kv-results dl{display:grid;gap:.5rem;margin:0}.kv-results dl>div{display:flex;justify-content:space-between;gap:.6rem;border-bottom:1px solid var(--vp-c-divider);padding:.35rem 0;font-size:.8rem}.kv-results dt{min-width:0;flex:1}.kv-results dd{margin:0;font-variant-numeric:tabular-nums;white-space:nowrap;color:var(--kv-ink)}@media(max-width:400px){.kv-layers{gap:.25rem}.kv-layers span,.kv-layers b,.kv-layers small{font-size:.66rem}.kv-results dl>div{display:block}.kv-results dd{margin:.2rem 0}}
</style>
