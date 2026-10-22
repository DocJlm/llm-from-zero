<script setup>
import {computed,ref,useId} from 'vue'
import {indexPoolState} from '../utils/index-pool.mjs'
const uid=useId(),visible=ref(8),query=ref(1),weighted=ref(false),leftPad=ref(0)
const result=computed(()=>indexPoolState({visible:visible.value,query:query.value,weighted:weighted.value,leftPad:leftPad.value}))
const n=x=>x.toFixed(6)
const stateLabel={future:'未到达',tail:'直接保留的尾部',chosen:'被卡片选中',skipped:'可见但未选'}
function reset(){visible.value=8;query.value=1;weighted.value=false;leftPad.value=0}
</script>
<template>
  <section class="branch-lab" data-index-pool :aria-labelledby="uid+'-title'">
    <header><span>索引分组工作台</span><small>8个标量键 · 原创手算例</small></header>
    <h3 :id="uid+'-title'">一张卡片选中哪四个位置？</h3>
    <p>完整组预算为4个位置，只选一张四词卡片；不足四个的可见尾部直接保留。卡片只负责筛位置，不是主注意力的输出。</p>
    <div class="branch-controls">
      <label :for="uid+'-visible'"><span>已读有效位置：<b data-value="visible">{{visible}}</b> / 8</span><input :id="uid+'-visible'" v-model.number="visible" type="range" min="1" max="8" step="1"></label>
      <label :for="uid+'-query'">查询方向<select :id="uid+'-query'" v-model.number="query"><option :value="1">+1：偏向较大键</option><option :value="-1">−1：偏向较小键</option></select></label>
      <label :for="uid+'-weight'">卡片权重<select :id="uid+'-weight'" v-model="weighted"><option :value="false">两组都均匀</option><option :value="true">第一组首项加权 7:1:1:1</option></select></label>
      <label :for="uid+'-pad'">左侧padding<select :id="uid+'-pad'" v-model.number="leftPad"><option :value="0">0个</option><option :value="3">3个，不占分组名额</option></select></label>
    </div>
    <ol class="branch-tokens" aria-label="输入位置与当前选择">
      <li v-for="i in leftPad" :key="'pad'+i" class="is-padding"><small>{{i-1}}</small><b>PAD</b><span>不分组</span></li>
      <li v-for="token in result.tokens" :key="'key'+token.position" :class="'is-'+token.state" :data-position="token.position"><small>位置{{token.position}}</small><b>{{token.state==='future'?'…':token.value}}</b><span>{{stateLabel[token.state]}}</span></li>
    </ol>
    <div class="branch-scroll" tabindex="0" role="region" aria-label="两张索引卡片，可横向滚动"><table><caption>完整组最后一个位置可见后，卡片才参与排序。同分选组号较小者。</caption><thead><tr><th scope="col">组</th><th scope="col">原位置</th><th scope="col">卡片值</th><th scope="col">查询分数</th><th scope="col">状态</th></tr></thead><tbody><tr v-for="g in result.groups" :key="g.id"><th scope="row">{{g.id+1}}</th><td>[{{g.positions.join(', ')}}]</td><td :data-value="'card-'+g.id">{{g.complete?n(g.card):'尚未完整'}}</td><td :data-value="'score-'+g.id">{{g.complete?n(g.score):'不参与'}}</td><td>{{!g.complete?'等待组尾':result.chosen.includes(g.id)?'选中':'未选'}}</td></tr></tbody></table></div>
    <div class="branch-metrics" aria-live="polite"><div><span>实际选中数</span><strong data-value="count">{{result.selected.length}}</strong></div><div><span>教师top4找回率</span><strong data-value="recall">{{n(result.recall)}}</strong></div><div><span>覆盖教师概率质量</span><strong data-value="mass">{{n(result.mass)}}</strong></div></div>
    <p class="branch-condition">选中原位置 <b data-value="selected">[{{result.selected.join(', ')}}]</b>；尾部 <b data-value="tail">[{{result.tail.join(', ')}}]</b>。<span data-value="condition">{{visible<4?'还没有完整卡片，此时只保留尾部。':visible<8?'第二组还未完整，不能利用它未来的键来改变第一组排序。':weighted?'这组固定权重会改变卡片排序，换查询方向再比较。':'平均值可能掩盖单个关键位置，试着加大第一项权重。'}}</span></p>
    <p class="branch-note">教师在当前可见原键上做softmax；不足4个可见位置时，教师top4也相应减少。三个指标回答不同问题，尾部使实际位置数可能超过4。数值显示六位。</p>
    <button type="button" @click="reset">恢复8个位置、均匀池</button>
  </section>
</template>
