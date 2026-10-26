<script setup>
import { computed, ref, useId } from 'vue'
import { rewardScores, netPreference } from '../utils/seed-image.mjs'
const uid = useId(), yesA = ref(40), mode = ref('raw'), emptyJudgment = ref(false)
const good = ref(60), same = ref(29), bad = ref(11)
const a = computed(() => emptyJudgment.value ? [0, 0, 100] : [yesA.value, 10, 90 - yesA.value])
const b = computed(() => emptyJudgment.value ? [0, 0, 100] : [60, 30, 10])
const view = computed(() => rewardScores(a.value, b.value, mode.value))
const preference = computed(() => netPreference(good.value, same.value, bad.value))
const percent = x => x === null ? '无定义' : `${(100 * x).toFixed(1)}%`
const verdict = computed(() => ({ A: '候选 A 更高', B: '候选 B 更高', tie: '两者同分', unavailable: '判断概率总和为零，无法二类归一化' }[view.value.winner]))
function reset() { yesA.value = 40; mode.value = 'raw'; emptyJudgment.value = false; good.value = 60; same.value = 29; bad.value = 11 }
function zero() { good.value = 0; same.value = 0; bad.value = 0 }
</script>
<template>
  <section class="seed-image-lab" data-reward-contract :aria-labelledby="uid + '-title'">
    <header>01 / 奖励的条件 <span>原创概率与计数示例</span></header>
    <h3 :id="uid + '-title'">候选没换，排名却变了</h3>
    <p>两张候选图各有一组判断概率。先保持这些数不变，只切换评分口径，再观察排名。</p>
    <div class="si-controls">
      <label :for="uid + '-mode'">评分口径<select :id="uid + '-mode'" v-model="mode" data-reward-mode><option value="raw">完整输出空间中的 P(yes)</option><option value="binary">仅在 yes / no 中归一化</option></select></label>
      <label :for="uid + '-yes'">候选 A 的 yes：{{yesA}}%（no固定10%）<input :id="uid + '-yes'" v-model.number="yesA" :disabled="emptyJudgment" type="range" min="0" max="90" step="1" data-reward-yes /></label>
    </div>
    <div class="si-candidates">
      <div v-for="(values, i) in [a, b]" :key="i" class="si-candidate">
        <b>候选 {{i ? 'B' : 'A'}}</b>
        <span class="si-score" :data-reward-score="i">{{percent(view.scores[i])}}</span>
        <div class="si-prob-bar" aria-hidden="true"><span v-for="(n,j) in values" :key="j" :class="['si-yes','si-no','si-other'][j]" :style="{width:n + '%'}"></span></div>
        <div class="si-bar-label">yes {{values[0]}}% · no {{values[1]}}% · 其他 {{values[2]}}%</div>
      </div>
    </div>
    <div class="si-verdict" :class="{warning:view.winner === 'unavailable'}" role="status" aria-live="polite"><strong data-reward-winner>{{verdict}}</strong><p>{{mode === 'raw' ? '分数直接取yes概率。' : '分数 = yes ÷ (yes + no)，忽略其他输出后重新分配比例。'}}这些是教学输入，不是实际裁判对图片的判断。</p></div>
    <div class="si-actions"><button type="button" @click="emptyJudgment = !emptyJudgment" data-reward-empty>{{emptyJudgment ? '返回有判断概率的例子' : '试试 yes 与 no 都为零'}}</button><button type="button" @click="reset" data-reward-reset>恢复初始例子</button></div>
    <h4>净偏好不能替代胜率</h4>
    <p class="si-note">Good是更好、Same是持平、Bad是更差。净偏好保留平局分母；没有比较时，两种比例都无定义。</p>
    <div class="si-controls">
      <label :for="uid + '-good'">Good：{{good}}<input :id="uid + '-good'" v-model.number="good" type="range" min="0" max="100" step="1" data-reward-good /></label>
      <label :for="uid + '-same'">Same：{{same}}<input :id="uid + '-same'" v-model.number="same" type="range" min="0" max="100" step="1" data-reward-same /></label>
      <label :for="uid + '-bad'">Bad：{{bad}}<input :id="uid + '-bad'" v-model.number="bad" type="range" min="0" max="100" step="1" data-reward-bad /></label>
    </div>
    <div class="si-ledger" role="status" aria-live="polite"><div><span>全部比较</span><strong data-reward-total>{{preference.total}}</strong></div><div><span>净偏好 (G−B) / 总数</span><strong data-reward-net>{{percent(preference.net)}}</strong></div><div><span>胜率 G / 总数</span><strong data-reward-win>{{percent(preference.win)}}</strong></div></div>
    <div class="si-actions"><button type="button" @click="good = 49; same = 51; bad = 0" data-reward-ties>49好、51平、0差</button><button type="button" @click="good = 74; same = 1; bad = 25" data-reward-mixed>74好、1平、25差</button><button type="button" @click="zero" data-reward-zero>尚无任何比较</button></div>
    <details><summary>为什么要把“其他输出”保留出来？</summary><p>完整概率不必全部集中在yes与no上。二类归一化改变了分母，甚至可能改变排名。RewardDance报告没有完整披露该归一化实现，本演示只比较两种明确定义的算术，不替官方补写实现。</p></details>
  </section>
</template>
<style scoped src="./seed-image-lab.css"></style>
