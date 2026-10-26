<script setup>
import { computed, ref, useId } from 'vue'
import { interpretationTrace } from '../utils/seed-audio.mjs'
const uid=useId(),now=ref(10),policy=ref('stable')
const result=computed(()=>interpretationTrace(now.value,policy.value))
const fmt=x=>x===null?'尚不能计算':x.toFixed(2)+'秒'
function reset(){now.value=10;policy.value='stable'}
</script>
<template>
  <section class="seed-audio-lab" data-interpretation-commit :aria-labelledby="uid+'-title'">
    <header>02 / 接收与提交<span>原创文字事件表，没有声学推理或真实同传</span></header>
    <h3 :id="uid+'-title'">首句都在第3秒出现，后面一样及时吗</h3>
    <div class="sa-controls">
      <label :for="uid+'-policy'">输出安排<select :id="uid+'-policy'" v-model="policy" data-commit-policy><option value="stable">逐段稳定提交</option><option value="late-tail">首段及时，后两段延后</option><option value="omit">漏掉第二段</option></select></label>
      <label :for="uid+'-time'">观察到第{{now}}秒<input :id="uid+'-time'" v-model.number="now" data-commit-time type="range" min="0" max="18" step="1" /></label>
    </div>
    <div class="sa-scroll" role="region" aria-label="语义片段接收与稳定提交时间，窄屏可横向滚动" tabindex="0"><table>
      <caption>预先冻结的三个语义单元</caption><thead><tr><th scope="col">内容</th><th scope="col">源片段结束</th><th scope="col">当前接收状态</th><th scope="col">稳定提交</th><th scope="col">完成后等待</th></tr></thead>
      <tbody><tr v-for="r in result.rows" :key="r.id"><th scope="row">{{r.id}}．{{r.text}}</th><td>{{r.end}}秒</td><td>{{r.completeInput?'完整片段可见':'尚未越过截止点'}}</td><td>{{r.committed?r.delivery+'秒':r.omitted&&now>=10?'已知遗漏':'尚未提交'}}</td><td :data-commit-lag="r.id">{{r.lag===null?'—':r.lag+'秒'}}</td></tr></tbody>
    </table></div>
    <div class="sa-cards" role="status" aria-live="polite">
      <div class="sa-card"><span>首个稳定输出时刻</span><b data-commit-first>{{fmt(result.firstStable)}}</b><small>从这段输入开始计时；未提交就无值</small></div>
      <div class="sa-card"><span>已提交的覆盖</span><b data-commit-coverage>{{result.coverage}} / {{result.denominator}}</b><small>遗漏不能从分母消失</small></div>
      <div class="sa-card"><span>完整三段平均等待</span><b data-commit-mean>{{fmt(result.fullMeanLag)}}</b><small>每段从源内容结束计时，不是论文AL公式</small></div>
    </div>
    <p>当前已提交子集的平均等待为{{fmt(result.coveredMeanLag)}}。只有三段全部交付，才显示完整平均；少交一段不能凭更小的子集均值获胜。</p>
    <p class="sa-note">为看清端点，本例规定每秒检查一次，只有源片段结束时间严格小于观察时刻才可提交。“稳定”指已提交文字不改写，和随机采样是否确定无关。三种安排的首段相同，后续等待与遗漏不同。</p>
    <button type="button" data-commit-reset @click="reset">恢复逐段提交</button>
  </section>
</template>
<style scoped src="./seed-audio-lab.css"></style>
