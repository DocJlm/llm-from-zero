<script setup>
import { ref, computed } from 'vue'
import data from '../data/future-tokens.json'
import { futureCell } from '../utils/future-tokens.mjs'

const line = ref(0)
const pos = ref(0)
const offset = ref(3)
const mode = ref('sequential')
const cell = computed(() => futureCell(data, mode.value, line.value, pos.value, offset.value))
const token = i => data.names[data.tokens[line.value][i]]
const reason = computed(() => {
  if (data.docs[line.value][pos.value] === -1) return '起点是 PAD。'
  const index = pos.value + offset.value
  if (index >= data.tokens[line.value].length) return '目标超出了这一行。'
  if (data.docs[line.value][index] === -1) return '目标落在 PAD 上。'
  return '目标越过文档边界。'
})
const roleNames = {anchor:'起点', teacher:'给定', target:'目标', other:''}
</script>

<template>
  <section class="future-tokens" aria-label="Lab49 多步预测逐格核对">
    <div class="settings">
      <label>输入行
        <select v-model.number="line">
          <option :value="0">第 0 行 · 两篇</option>
          <option :value="1">第 1 行 · 一篇</option>
        </select>
      </label>
      <label>预测结构
        <select v-model="mode">
          <option value="parallel">并列</option>
          <option value="sequential">顺序</option>
        </select>
      </label>
    </div>
    <div class="offsets" role="group" aria-label="预测偏移">
      <button v-for="n in [1,2,3]" :key="n" type="button" :aria-pressed="offset===n"
              @click="offset=n">偏移 {{ n }}</button>
    </div>
    <p>点格子选起点，数字表示位置。</p>
    <div class="tokens" role="group" aria-label="选择起点">
      <button v-for="(_,i) in data.tokens[line]" :key="i" type="button"
              :aria-pressed="pos===i" :class="cell.roles[i]" @click="pos=i"
              :aria-label="'位置 '+i+' '+token(i)+' '+roleNames[cell.roles[i]]">
        <small>{{ i }}</small>
        <b>{{ token(i) }}</b>
        <span>{{ roleNames[cell.roles[i]] }}</span>
      </button>
    </div>
    <div class="answer" role="status" aria-atomic="true">
      <strong>位置 {{ pos }} + {{ offset }} → {{ pos + offset }}</strong>
      <p class="activity">{{ cell.active ? '可构造表示' : '无法构造有效表示' }} · {{ cell.target === null ? '不计分' : '计分' }}</p>
      <p class="teacher-text" v-if="!cell.active">当前位置缺少有效输入，程序将占位输出归零。</p>
      <p class="teacher-text" v-else-if="cell.teacher.length">在原前缀后依次加入 {{ cell.teacher.map(token).join('、') }}。</p>
      <p class="teacher-text" v-else>只用本篇到位置 {{ pos }} 为止的前缀。</p>
      <p class="target-text" v-if="cell.target === null">{{ reason }}这一项的损失系数为 0。</p>
      <p class="target-text" v-else>目标是 {{ token(cell.target) }}。这一偏移共 <span style="white-space: nowrap">{{ data.counts[offset-1] }} 项</span>，每项系数为 {{ offset===1 ? '1/7' : cell.coefficient }}。</p>
    </div>
  </section>
</template>

<style scoped>
.future-tokens { background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); padding: clamp(12px, 3vw, 22px); margin: 1.4em 0; border-radius: 14px; line-height: 1.5; font-variant-numeric: tabular-nums; container-type: inline-size; }
.settings, .offsets, .tokens { display: grid; gap: .35em; }
.settings { grid-template-columns: repeat(auto-fit,minmax(min(100%,11em),1fr)); gap: .5em 1em; }
label { display: block; font-weight: 600; }
select, button { color: var(--vp-c-text-1); font: inherit; cursor: pointer; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .45em; min-height: 44px; }
select { display: block; appearance: auto; width: 100%; padding: .25em .4em; margin-top: .2em; }
.offsets { grid-template-columns: repeat(3,minmax(0,1fr)); margin-top: .7em; font-size: .91em; }
.tokens { grid-template-columns: repeat(8,minmax(0,1fr)); }
@container (max-width: 30em) { .tokens { grid-template-columns: repeat(4,minmax(0,1fr)); } }
.tokens button { min-width: 0; padding: .3em 0; display: grid; justify-items: center; font-size: .9em; }
.tokens span { font-size: .8em; min-height: 1.5em; }
.tokens b { font-weight: 650; }
button.teacher { background: var(--vp-c-brand-soft); color: var(--vp-c-brand-1); border-color: var(--vp-c-brand-1); }
button.target { color: #81400a; background: #fff3d6; border: 2px solid #bd7016; }
.dark button.target { background: #4d3517; color: #ffda9b; }
button[aria-pressed=true] { color: white; border-color: #15599b; background: #15599b; }
:is(button,select):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
p { margin: .65em 0; line-height: inherit; text-wrap: balance; }
.answer { margin-top: .9em; background: var(--vp-c-bg); border-radius: .6em; padding: .7em; }
.answer p { margin: .3em 0 0; text-wrap: pretty; }
.activity { color: var(--vp-c-brand-1); font-weight: 650; }
</style>
