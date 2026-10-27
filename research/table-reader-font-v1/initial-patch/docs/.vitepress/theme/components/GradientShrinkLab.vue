<script setup>
import {computed,ref,useId} from 'vue'
import example from '../data/gradient-shrink-case.json'
import {gradients,updateComparison,formatScalar as f} from '../utils/gradient-shrink.mjs'
const props=defineProps({mode:{type:String,default:'gradients'}}),uid=useId()
const alpha=ref(.1),path=ref('separate'),optimizer=ref('AdamW'),history=ref('fresh'),clip=ref('off')
const shared=computed(()=>path.value==='shared')
const gradientRows=computed(()=>['baseline','egs','forward_scale'].map(mode=>({mode,...gradients(example,Number(alpha.value),mode,shared.value)})))
const chosen=computed(()=>gradientRows.value[1])
const updates=computed(()=>updateComparison(example,{alpha:Number(alpha.value),optimizer:optimizer.value,history:optimizer.value==='AdamW'&&history.value==='one',clip:clip.value==='on'}))
const names={baseline:'原计算',egs:'只缩输入梯度',forward_scale:'直接缩前向', 'input-lr':'只降输入学习率'}
function reset(){alpha.value=.1;path.value='separate';optimizer.value='AdamW';history.value='fresh';clip.value='off'}
</script>

<template>
  <section class="gradient-shrink-lab" :data-gradient-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="gs-kicker">{{mode==='gradients'?'01 / 梯度从哪里回来':'02 / 参数实际走多远'}}</span><span>原创标量算式 · 不运行模型</span></header>
    <h3 :id="uid+'-title'">{{mode==='gradients'?'数值相同，反向路径可以不同':'梯度小十倍，更新也小十倍吗？'}}</h3>
    <p v-if="mode==='gradients'">固定e=2、目标=1；两个独立参数时w=3，共享时两处都使用e。损失是预测误差平方的一半。先猜结果，再改变α。</p>
    <p v-else>固定e=2、w=3、目标=1、学习率0.01。三种条件从相同参数和优化器状态出发；本面板无权重衰减，α只改变指定输入分支或输入学习率。</p>
    <div class="gs-controls">
      <div><label :for="uid+'-alpha'">输入分支倍率α</label><select :id="uid+'-alpha'" v-model="alpha"><option :value="1">1 · 保留全部</option><option :value="0.5">0.5 · 一半</option><option :value="0.1">0.1 · 十分之一</option><option :value="0">0 · 切断这条梯度</option></select></div>
      <div v-if="mode==='gradients'"><label :for="uid+'-path'">参数是否共享</label><select :id="uid+'-path'" v-model="path"><option value="separate">e和w是独立参数</option><option value="shared">同一个e用在两处</option></select></div>
      <template v-else>
        <div><label :for="uid+'-optimizer'">当前优化器</label><select :id="uid+'-optimizer'" v-model="optimizer"><option value="AdamW">AdamW · β为0.9/0.95</option><option value="SGD">SGD · 无动量</option></select></div>
        <div v-if="optimizer==='AdamW'"><label :for="uid+'-history'">共同起点</label><select :id="uid+'-history'" v-model="history"><option value="fresh">参数2/3，历史矩为0</option><option value="one">先共同完成一次原更新</option></select></div>
        <div><label :for="uid+'-clip'">本步全局裁剪</label><select :id="uid+'-clip'" v-model="clip"><option value="off">关闭</option><option value="on">两参数合计范数上限1</option></select></div>
      </template>
    </div>
    <template v-if="mode==='gradients'">
      <div class="gs-path" aria-live="polite"><span>EGS输入支路<br><strong data-value="input-path">{{f(chosen.inputPath)}}</strong></span><span>输出使用支路<br><strong data-value="output-path">{{f(chosen.outputPath)}}</strong></span><span>{{shared?'两条支路汇入e':'e只接收输入支路'}}<br><strong data-value="combined">{{f(chosen.embedding)}}</strong></span></div>
      <div class="gs-scroll" role="region" tabindex="0" aria-label="前向、损失和梯度对照，可横向滚动"><table><caption>{{shared?'同一个参数的两次使用，梯度相加':'两个独立参数，各自接收自己的梯度'}}</caption><thead><tr><th scope="col">条件</th><th scope="col">预测</th><th scope="col">损失</th><th scope="col">e梯度</th><th scope="col">w梯度</th></tr></thead><tbody><tr v-for="r in gradientRows" :key="r.mode" :data-row="r.mode" :class="{'gs-emphasis':r.mode==='egs'}"><th scope="row">{{names[r.mode]}}</th><td data-col="output">{{f(r.output)}}</td><td data-col="loss">{{f(r.loss)}}</td><td data-col="embedding">{{f(r.embedding)}}</td><td data-col="projection">{{f(r.projection)}}</td></tr></tbody></table></div>
      <p class="gs-explanation" aria-live="polite" data-value="explanation">{{shared?'e同时参与输入与输出；EGS只缩输入支路，所以α=0也可能有另一条梯度回来。w列为空，因为没有独立的w参数。':'EGS保留前向值，只改输入分支的导数。直接缩前向会改变预测和损失，连梯度方向都可能改变。'}}</p>
    </template>
    <template v-else>
      <p class="gs-condition" data-value="start">本步起点：e={{f(updates.before[0])}}，w={{f(updates.before[1])}}。{{updates.history?'历史来自一次无裁剪、无衰减的原Adam更新；三行共有同一份历史。':'本步从初始参数开始。'}}下表Δ=更新前−更新后，正值表示参数下降。</p>
      <div class="gs-scroll" role="region" tabindex="0" aria-label="参数更新对照，可横向滚动"><table><caption>Adam的ε=1e−8；表中数值按7位有效数字显示</caption><thead><tr><th scope="col">条件</th><th scope="col">e原梯度</th><th scope="col">裁剪系数</th><th scope="col">e实际Δ</th><th scope="col">w实际Δ</th></tr></thead><tbody><tr v-for="r in updates.rows" :key="r.mode" :data-row="r.mode" :class="{'gs-emphasis':r.mode==='egs'}"><th scope="row">{{names[r.mode]}}</th><td data-col="raw">{{f(r.raw[0])}}</td><td data-col="coefficient">{{f(r.coefficient)}}</td><td data-col="embedding">{{f(r.delta[0])}}</td><td data-col="projection">{{f(r.delta[1])}}</td></tr></tbody></table></div>
      <div class="gs-insight" aria-live="polite"><span>EGS后的输入参数下降量</span><strong data-value="delta">{{f(updates.rows[1].delta[0])}}</strong><p data-value="explanation">{{optimizer==='SGD'?(clip==='off'?'在这组无动量、无衰减、无裁剪的SGD条件下，缩梯度与缩学习率给出同一输入更新。':'全局裁剪同时依赖两个梯度；EGS改变范数后，另一参数的更新也会改变。'):updates.history?'历史矩仍参与本步。把α设为0，输入参数也可能继续移动；把输入学习率设为0则直接停止它的本步更新。':'Adam先按自己的梯度尺度归一化。正α下，第一次缩梯度未必按比例缩小更新；降低学习率则直接缩小这一步。'}}</p></div>
      <p class="gs-note">全局裁剪先于优化器，系数为min(1, 1/(总范数+10⁻⁶))。若启用裁剪，也观察w列。输入权重衰减是另一个条件，见下方实验文字；这里没有把它混入比较。</p>
    </template>
    <footer><span>实时算式计算；配套CPU程序可独立复查</span><button type="button" @click="reset">复位本例</button></footer>
  </section>
</template>

<style scoped>
.gradient-shrink-lab{--gs-ink:#285b67;--gs-warm:#966027;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--gs-ink);border-radius:4px;min-width:0;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
.gradient-shrink-lab header,.gradient-shrink-lab footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--vp-c-text-2)}.gs-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--gs-ink)}.gradient-shrink-lab h3{font-size:23px;line-height:1.5;margin:14px 0 18px}.gradient-shrink-lab p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.gs-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:22px 0}.gs-controls>div{min-width:0}.gradient-shrink-lab label{display:block;font-size:13px;font-weight:600}.gradient-shrink-lab select{width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit;font-size:13px}.gs-path{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;margin:24px 0;border:1px solid var(--vp-c-divider);background:var(--vp-c-divider)}.gs-path>span{padding:15px 10px;background:var(--vp-c-bg);font-size:12px;line-height:1.8;overflow-wrap:anywhere}.gs-path strong{font:600 24px/1.8 var(--vp-font-family-mono);color:var(--gs-ink)}.gs-scroll{max-width:100%;overflow:auto;margin:24px 0}.gradient-shrink-lab table{display:table;width:100%;margin:0;border-collapse:collapse;white-space:nowrap;font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-mono)}.gradient-shrink-lab caption{text-align:left;white-space:normal;padding:0 0 12px;color:var(--vp-c-text-2);font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-base)}.gradient-shrink-lab :is(td,th){min-width:0;padding:10px 8px;border:1px solid var(--vp-c-divider);text-align:right}.gradient-shrink-lab th:first-child{text-align:left;font-family:var(--vp-font-family-base);font-weight:600}.gradient-shrink-lab tr,.gradient-shrink-lab tr:nth-child(2n){background:var(--vp-c-bg)}.gradient-shrink-lab .gs-emphasis{background:color-mix(in srgb,var(--gs-ink) 10%,var(--vp-c-bg))}.gs-explanation,.gs-condition{border-left:3px solid var(--gs-warm);padding-left:12px}.gs-insight{padding:16px 0}.gs-insight>span{font-size:12px;color:var(--vp-c-text-2)}.gs-insight>strong{display:block;font:600 32px/1.6 var(--vp-font-family-mono);color:var(--gs-ink);overflow-wrap:anywhere}.gradient-shrink-lab .gs-note{font-size:12px;color:var(--vp-c-text-2)}.gradient-shrink-lab footer{margin-top:22px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}.gradient-shrink-lab button{min-height:44px;padding:10px 14px;border:1px solid var(--gs-ink);border-radius:3px;background:var(--vp-c-bg);color:var(--gs-ink);font:600 13px var(--vp-font-family-base);cursor:pointer}.gradient-shrink-lab :is(select,button,.gs-scroll):focus-visible{outline:3px solid var(--gs-ink);outline-offset:3px}
:global(.dark .gradient-shrink-lab){--gs-ink:#91cbd5;--gs-warm:#e7b779}
@media(max-width:640px){.gradient-shrink-lab{padding:18px 14px}.gradient-shrink-lab h3{font-size:20px}.gs-controls{grid-template-columns:1fr}.gs-path{grid-template-columns:1fr}.gs-path>span{display:flex;align-items:center;justify-content:space-between;gap:12px}.gs-path br{display:none}.gradient-shrink-lab :is(td,th){padding:8px 6px}}
</style>
