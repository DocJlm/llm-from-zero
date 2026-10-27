<script setup>
import { computed, ref, useId, watch } from 'vue'
import { frameTokenOptions, fpsOptions, visionBudget } from '../utils/seed-vision.mjs'
const uid = useId()
const fps = ref(2), frameTokens = ref(640), seconds = ref(120), overhead = ref(0)
const phaseMs = ref(0), eventStartMs = ref(280)
const period = computed(() => 1000 / fps.value)
const view = computed(() => visionBudget({ fps: fps.value, frameTokens: frameTokens.value, seconds: seconds.value,
  overhead: overhead.value, phaseMs: phaseMs.value, eventStartMs: eventStartMs.value }))
watch(fps, () => { phaseMs.value = 0 }, { flush: 'sync' })
const x = ms => 50 + ms / 2
function hitEvent() { phaseMs.value = (eventStartMs.value + 40) % period.value }
function reset() { fps.value = 2; frameTokens.value = 640; seconds.value = 120; overhead.value = 0; phaseMs.value = 0; eventStartMs.value = 280 }
</script>
<template>
  <section class="seed-vision-lab" data-vision-budget :aria-labelledby="uid + '-title'">
    <header>01 / 装得下，与采得到 <span>原创预算与时间示意</span></header>
    <h3 :id="uid + '-title'">短事件可能落在两帧之间</h3>
    <p>先选每帧表示长度，再看固定预算能装多少帧。下方只放大其中1秒：事件持续80毫秒，竖线是实际取样时刻。</p>
    <div class="seed-vision-controls">
      <label :for="uid + '-fps'">每秒计划取帧数<select :id="uid + '-fps'" v-model.number="fps" data-vision-fps><option v-for="n in fpsOptions" :key="n" :value="n">{{n}} 帧 / 秒</option></select></label>
      <label :for="uid + '-tokens'">每帧视觉token<select :id="uid + '-tokens'" v-model.number="frameTokens" data-vision-tokens><option v-for="n in frameTokenOptions" :key="n" :value="n">{{n}} token / 帧</option></select></label>
      <label :for="uid + '-seconds'">视频时长<select :id="uid + '-seconds'" v-model.number="seconds" data-vision-seconds><option :value="1">1 秒</option><option :value="120">120 秒</option><option :value="600">600 秒</option></select></label>
      <label :for="uid + '-overhead'">每帧附加开销<select :id="uid + '-overhead'" v-model.number="overhead" data-vision-overhead><option :value="0">只计视觉token</option><option :value="4">另计4 token（教学假设）</option></select></label>
    </div>
    <div class="seed-vision-ledger">
      <div><span>计划帧数</span><strong data-vision-requested>{{view.requestedFrames}}</strong></div>
      <div><span>81920预算最多容纳</span><strong data-vision-maximum>{{view.maximumFrames}}</strong></div>
      <div><span>本演示保留</span><strong data-vision-kept>{{view.keptFrames}}</strong></div>
    </div>
    <p class="seed-vision-note" data-vision-cost>全部计划需要 {{view.tokensNeeded}} token；本演示实际计入 {{view.tokensUsed}} token。{{view.allPlannedFramesFit ? '预算容得下全部计划帧。' : '按本演示的从头截取规则，预算用尽后停止。'}}</p>
    <div class="seed-vision-controls">
      <label :for="uid + '-event'">事件开始：{{eventStartMs}} 毫秒<input :id="uid + '-event'" v-model.number="eventStartMs" data-vision-event type="range" min="0" max="900" step="10" /></label>
      <label :for="uid + '-phase'">第一帧时刻：{{phaseMs}} 毫秒<input :id="uid + '-phase'" v-model.number="phaseMs" data-vision-phase type="range" min="0" :max="period - 10" step="10" /></label>
    </div>
    <div class="seed-vision-scroll" role="region" aria-label="一秒内事件与取帧时间图，可横向滚动" tabindex="0">
      <svg class="seed-vision-timeline" viewBox="0 0 600 180" role="img" :aria-label="`事件从${eventStartMs}到${eventStartMs + 80}毫秒，采样命中${view.hitTimesMs.length}次`">
        <line x1="50" y1="100" x2="550" y2="100" class="seed-axis" />
        <rect :x="x(eventStartMs)" y="40" width="40" height="60" class="seed-event" />
        <text :x="x(eventStartMs + 40)" y="29" text-anchor="middle">80毫秒事件</text>
        <g v-for="point in view.firstSecond" :key="point.timeMs" :data-sample-ms="point.timeMs" :data-hit="point.hit">
          <line :x1="x(point.timeMs)" y1="58" :x2="x(point.timeMs)" y2="112" :class="point.hit ? 'seed-hit-line' : 'seed-sample-line'" />
          <circle :cx="x(point.timeMs)" cy="100" r="6" :class="point.hit ? 'seed-hit-dot' : 'seed-sample-dot'" />
          <text :x="x(point.timeMs)" y="137" text-anchor="middle">{{point.timeMs}}</text>
        </g>
        <text x="50" y="167">0 毫秒</text><text x="550" y="167" text-anchor="end">1000 毫秒</text>
      </svg>
    </div>
    <p class="seed-scroll-help">图较宽时可左右滑动，查看完整的一秒时间轴。</p>
    <div class="seed-vision-actions"><button type="button" @click="hitEvent" data-vision-align>把一次采样移到事件中间</button><button type="button" @click="reset" data-vision-reset>恢复初始例子</button></div>
    <div class="seed-vision-verdict" :class="{ warning: !view.hitTimesMs.length }" role="status" aria-live="polite">
      <strong data-vision-hit>{{view.hitTimesMs.length ? '采样命中事件' : '采样没有命中事件'}}</strong>
      <p data-vision-hit-times>{{view.hitTimesMs.length ? `命中时刻：${view.hitTimesMs.join('、')} 毫秒。` : '提高单帧分辨率，也不能补回根本没有采到的时刻。'}}命中只表示取样时刻落在事件区间，不保证模型答对。</p>
    </div>
    <details><summary>哪些设置来自论文，哪些是这个演示的假设？</summary><p>81920单视频预算与六档帧表示来自Seed1.5-VL报告；4个附加token、80毫秒事件、从头截取及固定相位均为原创教学设置。官方完整预算分配和时间戳分词没有据此复现。事件区间左闭右开，结束时刻本身不算命中。</p></details>
  </section>
</template>
<style scoped src="./seed-vision-lab.css"></style>
