<script setup>
import { computed, ref } from 'vue'
import observations from '../../../../labs/20-text-tokenization/llama-samples.json'

const labels = ['纸船', '纸船靠岸了。', 'A paper boat.', '独木舟', '圆周率片段', '一个空格', '两个空格',
  '一轮结束', '消息结束', '图像标记', '右侧补齐', '预留标记 2']
const selected = ref(9)
const recognize = ref(true)
const item = computed(() => observations.cases[selected.value - 1])
const lines = computed(() => item.value.versions.map((version, i) => ({
  name: observations.implementations[i],
  ids: recognize.value ? version.allowed : item.value.literal,
  special: recognize.value && version.special,
  stop: recognize.value && version.in_stop
})))
const visible = s => s.replaceAll(' ', '␣')
</script>

<template>
  <section class="token-fields" aria-label="对照两版 Llama 分词结果">
    <div class="pick">
      <label>输入样例
        <select v-model.number="selected">
          <option v-for="(label, i) in labels" :key="i" :value="i + 1">{{ i + 1 }} · {{ label }}</option>
        </select>
      </label>
      <label><input type="checkbox" v-model="recognize">允许识别特殊项</label>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <div class="example"><span>相同的输入</span><strong>{{ visible(item.text) }}</strong></div>
      <div v-for="line in lines" :key="line.name" class="version">
        <div class="label">
          <b>{{ line.name }}</b>
          <span>{{ line.special ? '特殊项' : '普通文字' }} · {{ line.ids.length }} 个编号</span>
        </div>
        <div class="numbers">
          <b v-for="(id, index) in line.ids" :key="index" class="number" :class="{special:line.special}">{{ id }}</b>
        </div>
        <div class="stop">{{ line.stop ? '命中这版分词类的停止集合' : '未命中这版分词类的停止集合' }}</div>
      </div>
    </div>
    <div class="byte-title">如果只按普通文字读</div>
    <div class="pieces" aria-label="编号、十六进制字节和增量解码结果">
      <div v-for="(value, i) in item.literal" :key="i" class="piece">
        <b>{{ value }}</b><span>{{ item.hex[i] }}</span>
        <strong :class="{pending: !item.pieces[i]}">{{ visible(item.pieces[i]) || '等待' }}</strong>
      </div>
    </div>
    <div class="help">每格从上到下是编号、十六进制字节和这次能读出的文字。␣ 表示一个空格。</div>
  </section>
</template>

<style scoped>
.token-fields {
  container-type:inline-size;
  margin:1.25em 0;
  padding:.95em 0;
  border-block:1px solid var(--vp-c-divider);
  font-size:var(--ev-doc-font-size,16px);
  font-variant-numeric:tabular-nums;
  line-height:1.55;
}
.pick, .label, .example, label, .numbers, .pieces {display:flex; align-items:center; flex-wrap:wrap;}
.pick,.label,.example {justify-content:space-between; gap:.4em 1em;}
label {min-height:2.3em; gap:.5em; min-width:0; cursor:pointer;}
select {
  color:var(--vp-c-text-1); background:var(--vp-c-bg); font:inherit;
  appearance:auto; border:1px solid var(--vp-c-divider); border-radius:.3em;
  padding:.32em .45em; min-width:0;max-width:100%;
}
input {width:1.1em;height:1.1em;accent-color:var(--vp-c-brand-1);}
:focus-visible {outline:2px solid var(--vp-c-brand-1);outline-offset:.15em;}
.example {margin-top:.7em; background:var(--vp-c-bg-soft);padding:.6em .7em;}
.example strong {font-family:var(--vp-font-family-mono);overflow-wrap:anywhere;}
.example span,.label span,.help,.stop,.pending {color:var(--vp-c-text-2);}
.version {padding:.75em 0; border-bottom:1px solid var(--vp-c-divider);}
.numbers,.pieces {gap:.36em; margin:.45em 0;}
.number {background:var(--vp-c-default-soft);padding:.16em .45em; border-radius:.24em;}
.special {background:var(--vp-c-brand-soft);color:var(--vp-c-brand-1);}
.byte-title {font-weight:600; margin-top:.75em;}
.pieces {align-items:stretch;}
.piece {
  display:grid; gap:.18em; text-align:center; min-width:3.35em; max-width:100%;
  border:1px solid var(--vp-c-divider); border-radius:.35em; padding:.28em .46em;
  font-size:.93em; overflow-wrap:anywhere;
}
.piece span {color:var(--vp-c-brand-1); font-family:var(--vp-font-family-mono);}
.piece strong {border-top:1px dashed var(--vp-c-divider);padding-top:.1em;}
.stop,.help {font-size:.91em;}
@container (max-width:24em) {
  label:first-child {display:grid; width:100%; gap:.18em;}
  .example strong {flex-basis:100%;}
}
</style>
