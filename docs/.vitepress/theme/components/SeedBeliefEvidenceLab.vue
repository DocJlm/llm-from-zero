<script setup>
import { computed, ref, useId } from 'vue'
import { beliefLedger, evidencePresets, intervalOptions, revealBox } from '../utils/seed-adaptive-lab.mjs'
const uid=useId(),preset=ref('missing'),intervalChoices=ref([1,2,5]),marked=ref([false,false,false]),world=ref([1,2,2]),total=ref(4),minimum=ref(0),budget=ref(1)
const initial=computed(()=>intervalChoices.value.map(i=>intervalOptions[i]))
const visible=ref(initial.value.map(x=>[...x])),opened=ref([]),remaining=ref(1),observations=ref([])
const result=computed(()=>beliefLedger(visible.value,marked.value,total.value,minimum.value))
const statusText={PASS:'有依据：合格',FAIL:'有依据：不合格',UNRESOLVED:'信息仍不足'}
function reset(){visible.value=initial.value.map(x=>[...x]);opened.value=[];remaining.value=budget.value;observations.value=[]}
function load(){const p=evidencePresets[preset.value];intervalChoices.value=p.intervals.map(pair=>intervalOptions.findIndex(x=>x[0]===pair[0]&&x[1]===pair[1]));marked.value=[...p.marked];world.value=[...p.world];total.value=p.total;minimum.value=p.minimum;reset()}
function changeInterval(index,event){intervalChoices.value[index]=Number(event.target.value);const [l,u]=initial.value[index];if(world.value[index]<l||world.value[index]>u)world.value[index]=l;reset()}
function query(index){const next=revealBox(visible.value,world.value,opened.value,index,remaining.value);if(!next.accepted)return;visible.value=next.intervals;opened.value=next.opened;remaining.value=next.remaining;observations.value.push(`盒${index+1}返回${next.value}`)}
</script>
<template>
 <section class="branch-lab adaptive-lab" data-belief-evidence :aria-labelledby="uid+'-title'">
  <header>02 / 信息证据 <small>原创三盒子有限世界</small></header>
  <h3 :id="uid+'-title'">还有相反的可能世界，就还没有证明</h3>
  <label :for="uid+'-preset'">换一道例题</label><select :id="uid+'-preset'" v-model="preset" data-control="belief-preset" @change="load"><option v-for="(p,k) in evidencePresets" :key="k" :value="k">{{p.label}}</option></select>
  <div class="belief-boxes"><div v-for="(pair,i) in initial" :key="i" class="belief-box" :class="{opened:opened.includes(i)}">
   <h4>盒{{i+1}}</h4><label :for="uid+'-interval-'+i">初始可能值</label><select :id="uid+'-interval-'+i" v-model.number="intervalChoices[i]" :data-control="'belief-interval-'+i" @change="changeInterval(i,$event)"><option v-for="(x,j) in intervalOptions" :key="j" :value="j">{{x[0]===x[1]?x[0]:x[0]+'到'+x[1]}}</option></select>
   <label class="adaptive-checkbox"><input v-model="marked[i]" type="checkbox" :data-control="'belief-mark-'+i" @change="reset">计入标记下限</label>
   <p>当前已知<strong :data-value="'belief-visible-'+i">{{visible[i][0]===visible[i][1]?visible[i][0]:visible[i][0]+'～'+visible[i][1]}}</strong></p>
   <button type="button" :disabled="remaining===0||opened.includes(i)||visible[i][0]===visible[i][1]" @click="query(i)">查询盒{{i+1}}</button>
  </div></div>
  <div class="adaptive-controls triple"><div><label :for="uid+'-total'">全部数量不超过</label><select :id="uid+'-total'" v-model.number="total" data-control="belief-total" @change="reset"><option v-for="n in 7" :key="n" :value="n-1">{{n-1}}</option></select></div><div><label :for="uid+'-minimum'">标记数量不少于</label><select :id="uid+'-minimum'" v-model.number="minimum" data-control="belief-minimum" @change="reset"><option v-for="n in 7" :key="n" :value="n-1">{{n-1}}</option></select></div><div><label :for="uid+'-budget'">本轮查询上限</label><select :id="uid+'-budget'" v-model.number="budget" data-control="belief-budget" @change="reset"><option v-for="n in [0,1,2,3]" :key="n" :value="n">{{n}}</option></select></div></div>
  <p class="adaptive-verdict" data-value="belief-result" aria-live="polite">{{statusText[result.status]}}<span>{{result.total}}种相容世界：{{result.pass}}种合格、{{result.fail}}种不合格。剩余查询{{remaining}}次。</span></p>
  <ul class="belief-worlds" aria-label="相容世界及其是否合格"><li v-for="w in result.worlds" :key="w.values.join('-')" :class="{pass:w.pass}">{{w.values.join(' / ')}}<small>{{w.pass?'合格':'不合格'}}</small></li></ul>
  <p data-value="belief-observations">{{observations.length?observations.join('；'):'尚未取得新观察。'}}</p>
  <div class="adaptive-actions"><button type="button" @click="reset">重新开始本轮</button></div>
  <details class="belief-environment"><summary>演示环境保存了哪些真实值</summary><p>真实值{{world.join(' / ')}}由环境持有，查询后才进入可见区间。这里展示给读者检查；不把它们用于上方的证明判定。改区间、条件或预算会重新开始；新区间不包含旧真实值时，以新区间下界作为演示值。</p></details>
  <p class="branch-note">每个三元组依次对应盒1、2、3。此交互只允许合法且未确定的查询，按钮禁用不是Lab159对非法或重复尝试的收费演示；完整事件合同见实验页。</p>
 </section>
</template>
<style scoped src="./seed-adaptive-lab.css"></style>
