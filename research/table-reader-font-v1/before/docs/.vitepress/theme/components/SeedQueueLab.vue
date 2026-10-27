<script setup>
import {computed,ref,useId} from 'vue'
import {seedSchedule} from '../utils/seed-lab.mjs'
import observed from '../data/seed-queue-observation.json'
const uid=useId(),fraction=ref(.5),selected=ref(4)
const virtual=computed(()=>seedSchedule(fraction.value)),row=computed(()=>observed.rows[selected.value])
</script>
<template>
 <section class="branch-lab seed-queue" data-seed-queue :aria-labelledby="uid+'-title'">
  <header><span>03 / 等待与旧版本</span><small>虚拟调度＋真实记录，分开显示</small></header>
  <h3 :id="uid+'-title'">先到的任务能返回，慢任务不能消失</h3>
  <h4>一组虚拟任务</h4><p>8项预设任务、4个worker。下面的时间单位来自设定，不是实测秒数。</p>
  <label :for="uid+'-fraction'">收齐多少任务后先返回</label><select :id="uid+'-fraction'" v-model.number="fraction" data-control="queue-fraction"><option :value=".5">一半（4项）</option><option :value=".75">四分之三（6项）</option><option :value="1">全部（8项）</option></select>
  <div class="virtual-ledger" aria-live="polite"><p>先返回时刻 <strong data-value="queue-boundary">{{virtual.boundary}}</strong></p><p>已到 / 未到 <strong data-value="queue-pending">{{virtual.released}} / {{virtual.pending}}</strong></p><p>最终分母 <strong>8项</strong></p></div>
  <ol class="virtual-bars" aria-label="按完成时刻排列的虚拟任务"><li v-for="task in virtual.rows" :key="task.id" :class="{released:task.released}"><span>任务{{task.id}}</span><div class="bar-track"><i :style="{left:100*task.start/63+'%',width:100*task.duration/63+'%'}" /></div><span>{{task.finish}} · {{task.released?'已到':'未到'}}</span></li></ol>
  <p class="branch-condition" data-value="queue-service">最终完成时刻仍是63，服务量仍是141。早到组平均预设时长{{virtual.earlyMean.toFixed(3)}}，所有任务平均17.625；只留下早到项会改变分布。</p>
  <h4>一条实际生成的路线</h4><p>下面来自Lab157同一PPO轨迹的版本0、2、4回放。上面的比例控件不会改写这份真实记录。</p>
  <label :for="uid+'-row'">查看哪道诊断题</label><select :id="uid+'-row'" v-model.number="selected" data-control="queue-row"><option v-for="(item,index) in observed.rows" :key="item.id" :value="index">第{{index+1}}题 · 版本{{[...new Set(item.tokens.map(t=>t.version))].join('/')}}</option></select>
  <ol class="real-tokens" aria-label="真实动作及生成版本"><li v-for="(token,index) in row.tokens" :key="index"><strong>{{token.action}}</strong><span>版本{{token.version}}</span><small>概率{{Math.exp(token.logprob).toFixed(3)}}</small></li></ol>
  <p aria-live="polite" data-value="queue-real">{{row.tokens.length}}个最终动作；该题先前丢弃{{row.discarded_tokens}}个过旧前缀动作。完整规则：{{row.strict_success?'通过':'未通过'}}。</p>
  <p class="branch-note">整个8题队列实际生成56个token，最终保留48、重采前缀8，严格成功0/8。保存行为概率便于核查，但不能据此宣称混合版本的训练估计无偏。</p>
 </section>
</template>
<style scoped>
.seed-queue{border-top:3px solid #267b80}.seed-queue label{display:block;font-weight:650;margin:.8rem 0 .5rem;font-size:.9rem}.seed-queue select{width:100%;box-sizing:border-box;padding:.6rem;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:.9rem}.virtual-ledger{display:flex;flex-wrap:wrap;gap:.5rem 1.2rem}.virtual-ledger p{font-size:.85rem}.virtual-ledger strong{display:block;font-size:1.35rem;font-variant-numeric:tabular-nums}.virtual-bars,.real-tokens{list-style:none!important;padding:0!important}.virtual-bars li{display:grid;grid-template-columns:3.6em minmax(0,1fr) 6em;align-items:center;gap:.5rem;font-size:.78rem;margin:.55rem 0}.bar-track{height:.75rem;position:relative;background:var(--vp-c-bg);border-bottom:1px solid var(--vp-c-divider)}.bar-track i{display:block;height:.7rem;position:absolute;background:#ae5d35;border-radius:2px}.released .bar-track i{background:#267b80}.real-tokens{display:flex;flex-wrap:wrap;gap:.5rem}.real-tokens li{display:flex;flex-direction:column;gap:.2rem;background:var(--vp-c-bg);border-top:2px solid #267b80;padding:.5rem .7rem;margin:0!important}.real-tokens strong{font-family:var(--vp-font-family-mono);font-size:1.1rem}.real-tokens span,.real-tokens small{font-size:.75rem}.seed-queue select:focus-visible{outline:3px solid var(--vp-c-brand-1);outline-offset:3px}@media(max-width:450px){.virtual-bars li{grid-template-columns:3.2em minmax(0,1fr) 5.5em;font-size:.7rem}}
</style>
