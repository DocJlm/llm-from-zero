<script setup>
import {ref,computed,useId} from 'vue'
import {expertCapacity} from '../utils/expert-cache.mjs'
const uid=useId(),policy=ref('causal'),mode=ref('recycle'),capacity=ref(2),seed=ref(0),suffix=ref('one')
const result=computed(()=>expertCapacity({policy:policy.value,mode:mode.value,capacity:capacity.value,seed:seed.value,suffix:suffix.value}))
const expert=e=>e<0?'不走路由':'专家'+(e+1)
const reset=()=>{policy.value='causal';mode.value='recycle';capacity.value=2;seed.value=0;suffix.value='one'}
</script>
<template>
 <section class="branch-lab expert-capacity" data-expert-capacity :aria-labelledby="uid+'-title'">
  <header><span>01 / 谁先占用空位</span><small>原创调度算例 · 没有调用模型</small></header>
  <h3 :id="uid+'-title'">只改后四个词元，前四个会换专家吗？</h3>
  <div class="branch-controls">
   <label :for="uid+'-policy'">分配顺序<select :id="uid+'-policy'" v-model="policy" data-control="policy"><option value="causal">逐个到达：只看已经到达的词元</option><option value="batch">整批预留偏好：再回收溢出</option></select></label>
   <label :for="uid+'-mode'">专家满员时<select :id="uid+'-mode'" v-model="mode" data-control="mode"><option value="recycle">回收到其他空槽</option><option value="drop">丢弃这条路由</option><option value="dropless">取消容量上限</option></select></label>
   <label :for="uid+'-capacity'">每位专家容量<select :id="uid+'-capacity'" v-model.number="capacity" data-control="capacity"><option v-for="n in [0,1,2,3]" :key="n" :value="n">{{n}} 个词元</option></select></label>
   <label :for="uid+'-seed'">空槽选择偏移<select :id="uid+'-seed'" v-model.number="seed" data-control="seed"><option v-for="n in [0,1,2,3]" :key="n" :value="n">{{n}}</option></select></label>
   <label class="route-suffix" :for="uid+'-suffix'">后四个词元的偏好<select :id="uid+'-suffix'" v-model="suffix" data-control="suffix"><option value="one">全部偏好专家4</option><option value="mixed">交替偏好专家2、3</option></select></label>
  </div>
  <p class="route-caption">前四个始终偏好专家1。这里有四位路由专家，另有一位共享专家；整段8词元在一个容量窗口内。</p>
  <ol class="route-timeline" aria-label="八个词元的偏好和实际分配">
   <li v-for="(e,i) in result.chosen" :key="i" :data-token="i" :data-chosen="e" :class="{future:i>=4,dropped:e<0,rerouted:e>=0&&e!==result.preferred[i]}"><small>位置 {{i+1}}</small><span>想去 {{result.preferred[i]+1}}</span><b>{{e<0?'路由丢弃':'去 '+(e+1)}}</b></li>
  </ol>
  <div class="route-loads" aria-label="每位专家的实际负载"><div v-for="(n,i) in result.loads" :key="i"><span>专家{{i+1}}</span><strong :data-load="i">{{n}}</strong><small>{{mode==='dropless'?'不限容量':'容量 '+capacity}}</small></div></div>
  <div class="route-results" aria-live="polite">
   <p>共享专家处理 <b data-value="sharedRows">{{result.sharedRows}}</b> 行；路由专家接收 <b data-value="accepted">{{result.accepted}}</b> 行，丢弃 <b data-value="dropped">{{result.dropped}}</b> 条路由，重派 <b data-value="reassigned">{{result.reassigned}}</b> 个词元。</p>
   <p class="route-causality">换成另一种后缀，前四个位置有 <strong data-value="prefixChanges">{{result.prefixChanges}}</strong> 个改变分配。<span>{{policy==='causal'?'逐个到达时，未来偏好不能改变前方已做的选择。':'整批预留会先占用后方偏好的槽；出现0也只说明当前这个算例没有改变。'}}</span></p>
   <p v-if="mode!=='dropless'" class="route-caption">总容量{{result.totalSlots}}，仅由总量就可知至少丢弃{{result.minimumDrops}}条路由；接收更多不等于回答更准。</p>
  </div>
  <p class="branch-note">为了逐步复算，空槽按专家编号排列，本次选第“偏移＋从0计的位置”对剩余槽数取余的槽。它是确定的教学轮选；Lab145另用固定种子的随机空槽抽取。两者都须先规定分配顺序。</p>
  <div class="branch-actions"><button type="button" @click="suffix=suffix==='one'?'mixed':'one'">只更换后四个偏好</button><button type="button" @click="reset">恢复逐个回收</button></div>
 </section>
</template>
<style scoped>
.expert-capacity{--route-ink:#28595b;--route-warn:#8e4b14;border-top:3px solid var(--route-ink)}.dark .expert-capacity{--route-ink:#99d9ce;--route-warn:#f3bd8b}.route-suffix{grid-column:1/-1}.route-caption{font-size:.8rem;color:var(--vp-c-text-2)}.route-timeline{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.45rem;list-style:none!important;padding:0!important;margin:1rem 0!important}.route-timeline li{margin:0!important;padding:.6rem .3rem;border:1px solid var(--vp-c-divider);border-top:3px solid var(--route-ink);background:var(--vp-c-bg);text-align:center;min-width:0}.route-timeline small,.route-timeline span,.route-timeline b{display:block;line-height:1.8;font-size:.76rem}.route-timeline small{color:var(--vp-c-text-2)}.route-timeline b{color:var(--route-ink)}.route-timeline .future{border-top-style:dashed}.route-timeline .rerouted b,.route-timeline .dropped b{color:var(--route-warn)}.route-timeline .dropped{border-bottom:2px solid var(--route-warn)}.route-loads{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.3rem}.route-loads>div{border-bottom:1px solid var(--vp-c-divider);text-align:center;min-width:0;padding:.3rem}.route-loads span,.route-loads small{display:block;font-size:.72rem}.route-loads strong{display:block;font-size:1.4rem;font-variant-numeric:tabular-nums;color:var(--route-ink)}.route-loads small{color:var(--vp-c-text-2)}.route-results{font-size:.85rem}.route-causality{padding:.8rem;border-left:3px solid var(--route-ink);background:var(--vp-c-bg)}.route-causality span{display:block;margin-top:.4rem;color:var(--vp-c-text-2)}.route-causality strong{font-size:1.4rem;color:var(--route-ink)}@media(max-width:380px){.route-timeline{gap:.25rem}.route-timeline li{padding:.45rem .12rem}.route-timeline small,.route-timeline span,.route-timeline b{font-size:.7rem}}
</style>
