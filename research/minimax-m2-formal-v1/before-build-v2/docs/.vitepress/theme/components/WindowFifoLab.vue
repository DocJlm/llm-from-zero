<script setup>
import {computed,ref,useId} from 'vue'
import {windowExample} from '../utils/forge.mjs'
const uid=useId(),window=ref(4),slow=ref(9),step=ref(4)
const result=computed(()=>windowExample(window.value,slow.value,step.value))
const choose=w=>{window.value=w;slow.value=9;step.value=4}
const state=i=>result.value.selected.consumed.includes(i)?'此前已取走':i===result.value.selected.id?'本次取走':result.value.selected.ready.includes(i)?'窗口内已完成':result.value.selected.eligible.includes(i)?'窗口内待完成':'窗口外'
</script>
<template>
  <section class="branch-lab fifo-workbench" data-window-fifo :aria-labelledby="uid+'-title'">
    <header><span>任务排队工作台</span><small>限制插队，能否保持首批比例？</small></header>
    <h3 :id="uid+'-title'">八项任务，谁先进入训练？</h3>
    <div class="branch-actions" role="group" aria-label="选择取样窗口"><button type="button" @click="choose(1)">严格FIFO</button><button type="button" @click="choose(2)">窗口2</button><button type="button" @click="choose(4)">窗口4</button><button type="button" @click="choose(8)">全窗按完成顺序</button></div>
    <div class="branch-controls">
      <label :for="uid+'-window'">窗口宽度 <b>{{window}}</b><input :id="uid+'-window'" v-model.number="window" data-control="window" type="range" min="1" max="8" step="1"></label>
      <label :for="uid+'-slow'">长任务虚拟耗时 <b>{{slow}}</b><input :id="uid+'-slow'" v-model.number="slow" data-control="slow" type="range" min="2" max="12" step="1"></label>
      <label :for="uid+'-step'">查看第几次取样 <b>{{step}}</b><input :id="uid+'-step'" v-model.number="step" data-control="step" type="range" min="1" max="8" step="1"></label>
    </div>
    <div class="branch-metrics" aria-live="polite"><div><span>首四条中短任务占比</span><strong><span data-value="short">{{result.firstFourShort*100}}</span>%</strong></div><div><span>凑齐首四条的虚拟时间</span><strong data-value="time">{{result.firstBatchTime}}</strong></div><div><span>最大插队编号差</span><strong data-value="offset">{{result.maxOffset}}</strong></div></div>
    <p class="branch-condition" aria-live="polite">第{{step}}次：最老未取走的是任务<span data-value="oldest">{{result.selected.oldest+1}}</span>，本次取任务<span data-value="chosen">{{result.selected.id+1}}</span>，虚拟时间<span data-value="clock">{{result.selected.virtual_time}}</span>。窗口以最老未消费任务为锚。</p>
    <ol class="task-board" aria-label="八项任务在本次取样前的状态"><li v-for="(duration,i) in result.durations" :key="i" :class="{chosen:i===result.selected.id,short:i%2===1}"><div><b>任务{{i+1}} · {{i%2?'短':'长'}}</b><span>{{duration}}单位</span></div><div class="task-track" aria-hidden="true"><i :style="{width:duration/slow*100+'%'}"></i></div><small>{{state(i)}}</small></li></ol>
    <p class="queue-order"><b>完整取样顺序</b><span v-for="(r,i) in result.rows" :key="r.id" :class="{current:i===step-1}" :aria-current="i===step-1?'step':undefined">{{r.id+1}}<small>{{r.id%2?'短':'长'}}</small></span></p>
    <p class="branch-note">任务同时开始，短任务耗时固定1。窗口内选择完成时间最早的任务，平手按编号；不计训练耗时，不丢弃任务。这里的时间是人为输入，不是实测速度。八条最终都会被使用，首批比例仍可能改变。</p>
    <button type="button" @click="choose(4)">恢复窗口4</button>
  </section>
</template>
<style scoped>
.task-board{list-style:none!important;padding:0!important;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.65rem}.task-board li{margin:0!important;border:1px solid var(--vp-c-divider);border-left:4px solid var(--vp-c-text-2);padding:.6rem .7rem;background:var(--vp-c-bg);border-radius:6px;min-width:0}.task-board li.short{border-left-color:var(--vp-c-brand-1)}.task-board li.chosen{outline:2px solid var(--vp-c-brand-1);outline-offset:1px}.task-board li>div:first-child{display:flex;justify-content:space-between;gap:.4rem;flex-wrap:wrap}.task-board small{color:var(--vp-c-text-2)}.task-track{height:5px;background:var(--vp-c-bg-soft);margin:.45rem 0}.task-track i{display:block;height:100%;background:var(--vp-c-text-2)}.short .task-track i{background:var(--vp-c-brand-1)}.queue-order{display:flex;gap:.4rem;flex-wrap:wrap;align-items:center}.queue-order>b{width:100%}.queue-order>span{padding:.25rem .5rem;border:1px solid var(--vp-c-divider);border-radius:5px;font-variant-numeric:tabular-nums}.queue-order small{margin-left:.25rem;font-size:.75em;color:var(--vp-c-text-2)}.queue-order .current{outline:2px solid var(--vp-c-brand-1)}.fifo-workbench .branch-metrics>div{display:flex;flex-direction:column;justify-content:space-between}.fifo-workbench strong{white-space:nowrap}@media(max-width:480px){.fifo-workbench .branch-metrics{grid-template-columns:1fr}.fifo-workbench .branch-metrics>div{flex-direction:row;gap:.6rem;align-items:center}.task-board{grid-template-columns:1fr}.fifo-workbench .branch-condition{overflow-wrap:anywhere}}
</style>
