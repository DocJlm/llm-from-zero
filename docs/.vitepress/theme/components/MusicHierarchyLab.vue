<script setup>
import {ref,computed,useId} from 'vue'
import {causalVisibility} from '../utils/music-hierarchy.mjs'
const uid=useId(),frame=ref(1),depth=ref(3),leak=ref(false)
const result=computed(()=>causalVisibility({frame:frame.value,depth:depth.value,leak:leak.value}))
const reset=()=>{frame.value=1;depth.value=3;leak.value=false}
const label=c=>`帧${c.frame}，码本c${c.depth}，${c.role==='leaked'?'错误读入答案':c.target?'待预测':c.visible?'可用编号'+c.code:'不可见'}`
</script>
<template>
 <section class="branch-lab music-hierarchy" data-music-hierarchy :aria-labelledby="uid+'-title'">
  <header><span>两个方向，分别前进</span><small>4帧 · 每帧8层</small></header>
  <h3 :id="uid+'-title'">预测这个编号时，能读到哪些答案？</h3>
  <div class="branch-controls">
   <label :for="uid+'-frame'">当前时间帧：{{frame}}<input :id="uid+'-frame'" v-model.number="frame" data-control="frame" type="range" min="0" max="3" step="1"></label>
   <label :for="uid+'-depth'">本帧待预测码本<select :id="uid+'-depth'" v-model.number="depth" data-control="depth"><option v-for="d in 8" :key="d" :value="d-1">c{{d-1}}{{d===1?' · 语义层':' · 残差层'}}</option></select></label>
  </div>
  <label class="music-leak" :for="uid+'-leak'"><input :id="uid+'-leak'" v-model="leak" data-control="leak" type="checkbox">显示错误做法：提前读入待预测编号</label>
  <p class="music-legend">实底数字：可用来源；双边框问号：待预测；点号：不可见；“错”：答案泄漏。窄屏中c0至c7分两行排列。</p>
  <ol class="music-frames" aria-label="按时间和码本深度展开的编号">
   <li v-for="row in result.rows" :key="row.frame">
    <div class="music-frame-label"><b>帧{{row.frame}}</b><span>{{row.frame<frame?'已完成':row.frame===frame?'正在生成':'尚未生成'}}</span></div>
    <ol class="music-code-row"><li v-for="cell in row.cells" :key="cell.depth" :class="[cell.role,{visible:cell.visible,target:cell.target}]" :aria-label="label(cell)" :data-cell="`${cell.frame}-${cell.depth}`" :data-role="cell.role"><small>c{{cell.depth}}</small><b>{{cell.visible?cell.code:cell.target?'?':'·'}}</b><span v-if="cell.role==='leaked'">错</span></li></ol>
   </li>
  </ol>
  <div class="branch-metrics" aria-live="polite"><div><span>历史编号来源</span><strong data-value="history">{{result.historyCodes}}</strong></div><div><span>本帧已读编号</span><strong data-value="local">{{result.localCodes}}</strong></div><div><span>答案是否泄漏</span><strong data-value="leak">{{result.leaked?'是':'否'}}</strong></div></div>
  <p class="branch-condition" aria-live="polite"><strong data-value="target">{{result.target}}</strong> 由<span data-value="predictor">{{result.predictor}}</span>预测。{{depth===0?'合法输入中，本帧还没有可用编号。':'局部模型获得全局状态和本帧已经生成的前缀。'}}{{leak?'把当前答案送进输入，会让训练看起来过于容易。':''}}</p>
  <p class="branch-note">全局实际读入的是每帧反馈向量；表格展开它的编号来源，不把八个编号当成八个时间token。例子词表缩为16/8，编号为原创教学输入。这里画已输出帧，Music3的预备迭代另计。</p>
  <button type="button" @click="reset">恢复层次算例</button>
 </section>
</template>
<style scoped>
.music-leak{display:flex;align-items:flex-start;gap:.5rem;font-size:.85rem;line-height:1.6}.music-leak input{flex:none;margin-top:.3em}.music-legend{font-size:.75rem;color:var(--vp-c-text-2)}.music-frames,.music-code-row{list-style:none!important;padding:0!important}.music-frames{display:grid;gap:.8rem;margin:1rem 0!important}.music-frames>li{margin:0!important}.music-frame-label{display:flex;justify-content:space-between;gap:.5rem;font-size:.8rem;margin-bottom:.3rem}.music-frame-label span{color:var(--vp-c-text-2)}.music-code-row{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:.3rem;margin:0!important}.music-code-row>li{margin:0!important;min-width:0;text-align:center;border:1px dashed var(--vp-c-divider);border-radius:5px;padding:.3rem .05rem;background:var(--vp-c-bg)}.music-code-row small,.music-code-row b,.music-code-row span{display:block}.music-code-row small{font-size:.68rem}.music-code-row b{font-size:1rem;font-variant-numeric:tabular-nums}.music-code-row span{font-size:.65rem}.music-code-row .visible{background:var(--vp-c-brand-soft);border-style:solid}.music-code-row .local{border-color:var(--vp-c-brand-1)}.music-code-row .target{border:3px double var(--vp-c-brand-1);padding:calc(.3rem - 2px) 0}.music-code-row .leaked{background:var(--vp-c-danger-soft);border-color:var(--vp-c-danger-1)}@media(max-width:420px){.music-code-row{grid-template-columns:repeat(4,minmax(0,1fr));gap:.25rem}.music-code-row b{font-size:1.1rem}.music-code-row small{font-size:.75rem}.music-frame-label{font-size:.75rem}}
</style>
