<script setup>
import { computed, ref, useId } from 'vue'
import { timelineEvidence } from '../utils/seed-video.mjs'
const uid = useId(), delay = ref(250), swap = ref(false), reverse = ref(false), omit = ref(false), correct = ref(false)
const result = computed(() => timelineEvidence(delay.value, swap.value, reverse.value, omit.value, correct.value))
const x = ms => 80 + ms * 450 / 3000
const seconds = ms => (ms / 1000).toFixed(2) + '秒'
function reset() { delay.value = 250; swap.value = false; reverse.value = false; omit.value = false; correct.value = false }
</script>
<template>
  <section class="seed-video-lab" data-av-timeline :aria-labelledby="uid+'-title'">
    <header>02 / 事件对应 <span>原创时间标记 · 不播放声音</span></header>
    <h3 :id="uid+'-title'">总时长一样，事件也可能错开</h3>
    <p>画面里有三次发声：甲的第一句、乙的回应、甲的结尾。我们已人工知道事件1、2、3的对应关系，再检查时刻和角色。</p>
    <div class="sv-controls">
      <label :for="uid+'-delay'">声音整体偏移：{{delay}}毫秒<input :id="uid+'-delay'" v-model.number="delay" type="range" min="-400" max="400" step="50" data-av-delay /></label>
    </div>
    <div class="sv-checks">
      <label><input v-model="swap" type="checkbox" data-av-swap /> 把事件1、2的说话者对调</label>
      <label><input v-model="reverse" type="checkbox" data-av-reverse /> 把声音事件顺序倒过来</label>
      <label><input v-model="omit" type="checkbox" data-av-omit /> 漏掉事件2</label>
      <label><input v-model="correct" type="checkbox" data-av-correct /> 按已知事件对应关系校正整体偏移</label>
    </div>
    <div class="sv-scroll" tabindex="0" role="region" aria-label="事件时间轴；可横向滚动">
      <svg class="sv-timeline" viewBox="0 0 570 200" aria-hidden="true">
        <text x="8" y="58">画面</text><text x="8" y="132">声音</text>
        <line x1="80" y1="66" x2="530" y2="66" /><line x1="80" y1="140" x2="530" y2="140" />
        <g v-for="n in [0,1,2,3]" :key="n"><line class="sv-tick" :x1="x(n*1000)" y1="32" :x2="x(n*1000)" y2="155" /><text :x="x(n*1000)" y="183" text-anchor="middle">{{n}}秒</text></g>
        <g v-for="row in result.rows" :key="row.id"><line v-if="row.audio" class="sv-match" :x1="x(row.visual.time)" y1="66" :x2="x(row.audio.time-result.correction)" y2="140" />
          <circle :cx="x(row.visual.time)" cy="66" r="7" /><text :x="x(row.visual.time)" y="49" text-anchor="middle">{{row.id+1}}·{{row.visual.actor}}</text>
          <template v-if="row.audio"><rect :x="x(row.audio.time-result.correction)-6" y="134" width="12" height="12" /><text :x="x(row.audio.time-result.correction)" y="121" text-anchor="middle">{{row.id+1}}·{{row.audio.actor}}</text></template>
        </g>
      </svg>
    </div>
    <p class="sv-note">窄屏可横向查看时间轴和下表。勾选校正后，声音位置减去估计偏移 {{result.correction}} 毫秒。</p>
    <div class="sv-scroll" tabindex="0" role="region" aria-label="事件检查表；可横向滚动">
      <table class="sv-table"><thead><tr><th>事件</th><th>画面时刻</th><th>{{correct ? '校正后声音' : '声音时刻'}}</th><th>声音角色</th><th>两项都对</th></tr></thead>
        <tbody><tr v-for="row in result.rows" :key="row.id"><td>{{row.id+1}}·{{row.visual.actor}}</td><td>{{seconds(row.visual.time)}}</td><td>{{row.audio ? seconds(row.audio.time-result.correction) : '缺失'}}</td><td>{{row.audio?.actor ?? '缺失'}}</td><td :class="row.joint ? 'sv-good' : 'sv-caution'" :data-av-row="row.id">{{row.joint ? '通过' : '未通过'}}</td></tr></tbody>
      </table>
    </div>
    <div class="sv-ledger" role="status" aria-live="polite"><div><span>时刻对齐</span><strong data-av-timing>{{result.timing}} / 3</strong></div><div><span>角色正确</span><strong data-av-identity>{{result.identity}} / 3</strong></div><div><span>同时满足</span><strong data-av-joint>{{result.joint}} / 3</strong></div></div>
    <div class="sv-verdict" :class="{warning:result.joint<3}"><strong>校正时间，不能代替检查内容</strong><p>本例允许80毫秒误差，这是原创练习阈值。漏掉的事件仍在三个请求的分母中。整体延迟、角色错配、事件倒序是不同问题；这里没有做自动口型识别或音频质量测试。</p></div>
    <button type="button" @click="reset" data-av-reset>恢复250毫秒错位例子</button>
  </section>
</template>
<style scoped src="./seed-video-lab.css"></style>
