<script setup>
import { computed, ref } from 'vue'
import measured from '../../../../labs/192-chart-evidence/results.json'

const charts = import.meta.glob('../../../../labs/192-chart-evidence/charts/*.png', {
  eager: true, query: '?url', import: 'default'
})
const edit = ref('same')
const order = ref('am-first')
const palette = ref('blue-am')
const rule = ref('follow_am')
const row = computed(() => measured.rows.find(r => r.edit === edit.value && r.order === order.value && r.palette === palette.value))
const source = computed(() => charts['../../../../labs/192-chart-evidence/charts/' + row.value.file])
const answer = computed(() => row.value.answers[rule.value])
const marker = computed(() => ({
  left: ((answer.value.point[0] + 0.5) / 356 * 100) + '%',
  top: ((answer.value.point[1] + 0.5) / 204 * 100) + '%'
}))
const alt = computed(() => {
  const values = row.value.answers
  const orderText = order.value === 'am-first' ? '早班在上' : '晚班在上'
  return '归还册数横条图，' + orderText + '。A 架早班 12，晚班 16。B 架早班 ' +
    values.follow_am.value + '，晚班 ' + values.follow_pm.value + '。圆圈标出所选读法取数的位置。'
})
</script>

<template>
  <section class="shelf-exercise" aria-label="归还册数读图练习">
    <div class="choices">
      <label>图中册数
        <select v-model="edit">
          <option value="same">两班都是 20 册</option>
          <option value="target1">晚班多 1 册</option>
          <option value="target4">晚班多 4 册</option>
          <option value="other1">早班多 1 册</option>
          <option value="other4">早班多 4 册</option>
        </select>
      </label>
      <label>条形顺序
        <select v-model="order">
          <option value="am-first">早班在上</option><option value="pm-first">晚班在上</option>
        </select>
      </label>
      <label>图例配色
        <select v-model="palette">
          <option value="blue-am">蓝色是早班</option><option value="blue-pm">蓝色是晚班</option>
        </select>
      </label>
      <label>取数方法
        <select v-model="rule">
          <option value="follow_am">按早班图例取数</option>
          <option value="upper_bar">总取 B 架上方条</option>
          <option value="follow_pm">按晚班图例取数</option>
        </select>
      </label>
    </div>
    <div class="figure">
      <img :src="source" :alt="alt" width="356" height="204">
      <span class="marker" :style="marker" aria-hidden="true"></span>
    </div>
    <p aria-live="polite">读得 <strong>{{ answer.value }} 册</strong>，晚班实际为 {{ row.target }} 册。{{ answer.exact ? '数字完全相同' : '数字有差异' }}，{{ answer.within_five_percent ? '在 5% 误差内' : '超出 5% 误差' }}。圈出的点在{{ answer.located ? '晚班' : '早班' }}条形内。</p>
  </section>
</template>

<style scoped>
.shelf-exercise { margin: 1.2rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .5rem; }
.choices { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 11rem), 1fr)); gap: .65rem 1rem; }
.choices label { display: grid; gap: .2rem; font-weight: 600; }
.choices select { appearance: auto; width: 100%; padding: .35rem; border: 1px solid var(--vp-c-divider); border-radius: .3rem; background: var(--vp-c-bg); color: var(--vp-c-text-1); font: inherit; }
.figure { position: relative; width: 100%; max-width: 32rem; margin: 1rem auto; }
.figure img { display: block; width: 100%; height: auto; border-radius: .2rem; }
.marker { position: absolute; width: 2.6%; aspect-ratio: 1; border: 1.5px solid #162430; border-radius: 50%; box-shadow: 0 0 0 1px white; transform: translate(-50%,-50%); pointer-events: none; }
.shelf-exercise p { margin: .75rem 0 0; }
</style>
