<script setup>
import { computed, ref, useId } from 'vue'
import { imageCost, imageQuality } from '../utils/seed-image.mjs'
const uid = useId(), task = ref('generation'), calls = ref(6), perCall = ref(1), overhead = ref(20)
const quality = computed(() => imageQuality(task.value, calls.value))
const view = computed(() => imageCost(quality.value.calls, calls.value, perCall.value, overhead.value))
const bars = computed(() => [{label:'原方案', calls:quality.value.calls, total:view.value.oldCost}, {label:'少步方案', calls:calls.value, total:view.value.newCost}])
const signed = x => `${x > 0 ? '+' : ''}${x.toFixed(task.value === 'generation' ? 4 : 3)}`
function reset() { task.value = 'generation'; calls.value = 6; perCall.value = 1; overhead.value = 20 }
</script>
<template>
  <section class="seed-image-lab" data-image-acceleration :aria-labelledby="uid + '-title'">
    <header>02 / 加速的分母 <span>原创成本算术 · 原表分项对照</span></header>
    <h3 :id="uid + '-title'">少调用几次，整次请求快多少</h3>
    <p>调用次数采用报告的方案，成本单位由你设置。它们不是毫秒或实测GPU耗时；两种方案都要承担相同的固定开销。</p>
    <div class="si-controls">
      <label :for="uid + '-task'">比较任务<select :id="uid + '-task'" v-model="task" data-image-task><option value="generation">生成：100-NFE基线</option><option value="editing">编辑：132-NFE基线</option></select></label>
      <label :for="uid + '-calls'">少步方案<select :id="uid + '-calls'" v-model.number="calls" data-image-calls><option :value="6">6 NFE</option><option :value="1">1 NFE</option></select></label>
      <label :for="uid + '-unit'">每次调用：{{perCall}} 单位<input :id="uid + '-unit'" v-model.number="perCall" type="range" min="1" max="10" step="1" data-image-unit /></label>
      <label :for="uid + '-fixed'">每请求固定开销：{{overhead}} 单位<input :id="uid + '-fixed'" v-model.number="overhead" type="range" min="0" max="200" step="10" data-image-fixed /></label>
    </div>
    <div class="si-ledger"><div><span>调用次数之比</span><strong data-image-nfe-ratio>{{view.callRatio.toFixed(2)}}×</strong></div><div><span>完整请求成本之比</span><strong data-image-request-ratio>{{view.requestRatio.toFixed(2)}}×</strong></div><div><span>少步方案总成本</span><strong data-image-new-cost>{{view.newCost}}</strong></div></div>
    <div v-for="(bar,i) in bars" :key="bar.label" class="si-cost-row">
      <div class="si-cost-label"><b>{{bar.label}}</b><span>{{overhead}} + {{bar.calls}} × {{perCall}} = {{bar.total}}</span></div>
      <div class="si-cost-track" aria-hidden="true"><div class="si-cost-total" :style="{width:100 * bar.total / view.oldCost + '%'}"><div class="si-fixed" :style="{width:100 * overhead / bar.total + '%'}"></div><div class="si-variable" :style="{width:100 * bar.calls * perCall / bar.total + '%'}"></div></div></div>
    </div>
    <p class="si-note">暖色是固定开销，蓝色是调用开销；数字给出完整分解。</p>
    <div class="si-verdict" role="status" aria-live="polite"><strong>{{overhead ? '固定开销降低了完整请求的加速比' : '固定开销为零，两种比值相等'}}</strong><p>这里还假设每次调用成本相同。真实系统的分支、缓存、批量和权重调度也会影响耗时，需另作相同范围的计时。</p></div>
    <div class="si-actions"><button type="button" @click="overhead = 0" data-image-no-fixed>暂时移除固定开销</button><button type="button" @click="reset" data-image-reset>恢复初始例子</button></div>
    <h4>再看质量：整体与子项分开</h4>
    <p class="si-note">Hyper-BAGEL v1 {{quality.table}}，{{quality.unit}}。基线取报告重测结果；差值没有置信区间，不用微小增幅宣称显著领先。</p>
    <div class="si-scroll" role="region" tabindex="0" aria-label="历史质量分项，可横向滚动"><table class="si-table"><thead><tr><th scope="col">指标</th><th scope="col">重测基线</th><th scope="col">{{calls}} NFE</th><th scope="col">差值</th></tr></thead><tbody><tr v-for="(row,i) in quality.rows" :key="row.label" :data-image-quality="i"><th scope="row">{{row.label}}</th><td>{{row.baseline.toFixed(task === 'generation' ? 4 : 3)}}</td><td>{{row.current.toFixed(task === 'generation' ? 4 : 3)}}</td><td :class="row.change < 0 ? 'si-down' : 'si-up'">{{signed(row.change)}}</td></tr></tbody></table></div>
    <p class="si-scroll-help">窄屏可左右滑动表格；负号表示该子项下降。</p>
    <details><summary>这些数据能证明所有能力“无损”吗？</summary><p>不能。6-NFE总体分数接近基线，同时存在下降子项；1-NFE还体现更明显折中。调用次数比来自预算，成本图来自原创假设，质量表来自固定论文，三者不能混写成一个实测结论。<a href="https://arxiv.org/abs/2509.18824v1">查看原报告</a>。</p></details>
  </section>
</template>
<style scoped src="./seed-image-lab.css"></style>
