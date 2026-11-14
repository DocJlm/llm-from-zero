<script setup>
import { computed, ref } from 'vue'
import pages from '../../../../labs/168-document-blocks/pages/annotations.json'
import observations from '../../../../labs/168-document-blocks/windows-observations.json'
import scores from '../../../../labs/168-document-blocks/windows-score.json'
import cases from '../../../../labs/168-document-blocks/reference.json'
import monday from '../../../../labs/168-document-blocks/pages/page-0.png'
import tuesday from '../../../../labs/168-document-blocks/pages/page-1.png'

const pageIndex = ref(0)
const regionKey = ref('time')
const showWords = ref(true)
const selectedCase = ref('reference')
const images = [monday, tuesday]
const regions = { header: '页眉', title: '大厅名', day: '星期', time: '独立时间', table: '开放时间表' }
const names = {
  reference: '保留原记录', missing_confidence: '删去分数', swapped_roles: '交换页眉与标题类型',
  wrong_page: '改错页号', column_order: '交换两栏顺序', lost_colspan: '缩短跨列表头',
  wrong_time: '抄错时间', missing_title: '漏掉大厅名'
}
const metrics = { coverage: '覆盖', text: '文字', role: '类型', location: '位置', table: '表格结构', order: '阅读顺序' }
const page = computed(() => pages[pageIndex.value])
const block = computed(() => page.value.blocks.find(item => item.key === regionKey.value))
const score = computed(() => scores.pages[pageIndex.value].blocks.find(item => item.key === regionKey.value))
const words = computed(() => observations.pages[pageIndex.value].lines.flatMap(line => line.words))
const report = computed(() => cases.find(item => item.case === selectedCase.value))
const errors = computed(() => Object.entries(report.value.errors).filter(([, ids]) => ids.length))

function place([left, top, right, bottom]) {
  const [width, height] = page.value.dimensions
  return {
    left: left / width * 100 + '%', top: top / height * 100 + '%',
    width: (right - left) / width * 100 + '%', height: (bottom - top) / height * 100 + '%'
  }
}
</script>

<template>
  <section class="document-blocks" aria-label="预约牌区域与词框对照">
    <div class="controls">
      <label>预约牌
        <select v-model="pageIndex">
          <option :value="0">星期一</option><option :value="1">星期二</option>
        </select>
      </label>
      <label>查看区域
        <select v-model="regionKey">
          <option v-for="(name, key) in regions" :key="key" :value="key">{{ name }}</option>
        </select>
      </label>
      <label class="toggle"><input v-model="showWords" type="checkbox"> 显示识别词框</label>
    </div>
    <figure>
      <div class="board">
        <img :src="images[pageIndex]" width="480" height="320"
          :alt="pageIndex === 0 ? '星期一预约牌，BLUE HALL，开放时间从 09:00 到 18:00' : '星期二预约牌，GOLD HALL，开放时间从 09:00 到 20:00'">
        <span class="region-frame" aria-hidden="true" :style="place(block.box)"></span>
        <template v-if="showWords">
          <span v-for="(word, i) in words" :key="i" class="word-frame" aria-hidden="true" :style="place(word.box)"></span>
        </template>
      </div>
      <figcaption>蓝色实线标出所选参考区域。橙色虚线标出 Windows 英文 OCR 在整页找到的词。</figcaption>
    </figure>
    <p class="transcription" aria-live="polite">
      {{ regions[regionKey] }}印有 <strong>{{ score.reference }}</strong>。该区域{{ score.observed ? '识别为 ' + score.observed + '，与参考文字相符。' : '没有收到词框。' }}
    </p>
    <label class="case-label">改动结构记录
      <select v-model="selectedCase">
        <option v-for="item in cases" :key="item.case" :value="item.case">{{ names[item.case] }}</option>
      </select>
    </label>
    <div class="case-result" aria-live="polite">
      <p>提交 {{ report.present }} / {{ report.expected }} 块，{{ report.missing_confidence }} 块缺少分数。</p>
      <ul v-if="errors.length">
        <li v-for="[metric, ids] in errors" :key="metric">{{ metrics[metric] }}有差异：{{ ids.join('、') }}</li>
      </ul>
      <p v-else>六项结构和文字检查均通过。</p>
    </div>
  </section>
</template>

<style scoped>
.document-blocks { margin: 1.5rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .6rem; }
.controls { display: flex; align-items: end; flex-wrap: wrap; gap: .6rem 1rem; }
label { display: grid; gap: .2rem; max-width: 100%; }
select { padding: .25em .55em; border: 1px solid var(--vp-c-divider); border-radius: .3em; color: var(--vp-c-text-1); background: var(--vp-c-bg); font: inherit; max-width: 100%; }
.toggle { display: flex; align-items: center; gap: .35rem; }
.toggle input { appearance: auto; width: 1em; height: 1em; }
figure { margin: 1rem 0 .5rem; }
.board { position: relative; width: min(100%, 480px); }
.board img { display: block; width: 100%; height: auto; margin: 0; }
.region-frame, .word-frame { position: absolute; pointer-events: none; box-sizing: border-box; }
.region-frame { border: 2px solid #1553ad; }
.word-frame { border: 1px dashed #a33b00; }
figcaption { margin-top: .35rem; color: var(--vp-c-text-2); font-size: .9em; }
.case-label { width: fit-content; }
.case-result p { margin: .4em 0; }
</style>
