<script setup>
import { computed, ref } from 'vue'
import measured from '../data/token-examples.json'
const mode = ref('codepoints')
const text = ref('今天学习 Python。')
const selected = ref(2)
const sample = computed(() => measured.examples[selected.value])
const inputText = computed(() => mode.value === 'real' ? sample.value.text : text.value)
const byteValues = computed(() => Array.from(new TextEncoder().encode(inputText.value)))
const codepoints = computed(() => Array.from(inputText.value))
const pieces = computed(() => {
  if (mode.value === 'bytes') return byteValues.value.map(value => ({ label: String(value), detail: '一个 UTF-8 字节' }))
  if (mode.value === 'real') return sample.value.ids.map((id, i) => ({
    label: sample.value.pieces[i].includes('\uFFFD') ? '部分字节' : visible(sample.value.pieces[i]),
    detail: `token 编号 ${id}`, partial: sample.value.pieces[i].includes('\uFFFD')
  }))
  return codepoints.value.map(value => ({ label: visible(value), detail: `U+${value.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')}` }))
})
function visible(value) {
  return value.replaceAll(' ', '␠').replaceAll('\n', '↵').replaceAll('\t', '⇥').replaceAll('\u200D', '连接符')
}
</script>

<template>
  <section class="token-explorer" aria-label="文字切分观察器">
    <fieldset>
      <legend>同一段文字，换一种切法</legend>
      <label><input v-model="mode" type="radio" value="codepoints" name="token-view" /> Unicode 码点</label>
      <label><input v-model="mode" type="radio" value="bytes" name="token-view" /> UTF-8 字节</label>
      <label><input v-model="mode" type="radio" value="real" name="token-view" /> 真实分词样例</label>
    </fieldset>
    <template v-if="mode === 'real'">
      <label class="input-label" for="token-sample">选择已核对的样例</label>
      <select id="token-sample" v-model.number="selected">
        <option v-for="(item, i) in measured.examples" :key="i" :value="i">{{ item.label }}：{{ visible(item.text) }}</option>
      </select>
      <p class="token-note">这里展示固定版本 Pythia 分词器的实际结果。若要自行输入文字，可以切换到码点或字节模式。</p>
      <p class="sample-text">输入：<code>{{ visible(sample.text) }}</code></p>
    </template>
    <template v-else>
      <label class="input-label" for="token-text">输入一小段文字</label>
      <textarea id="token-text" v-model="text" maxlength="160" rows="2" spellcheck="false"></textarea>
      <p class="token-note">可以试“你好”、“hello”、“ hello”或“👩‍💻”。码点与字节模式是表示方法演示，不是模型的真实分词结果。</p>
    </template>
    <p class="token-count" role="status">{{ codepoints.length }} 个码点 · {{ byteValues.length }} 个 UTF-8 字节<template v-if="mode === 'real'"> · {{ sample.ids.length }} 个 token</template></p>
    <ol v-if="pieces.length" class="token-pieces">
      <li v-for="(piece, i) in pieces" :key="i" :class="{ partial: piece.partial }">
        <span>{{ piece.label }}</span><small>{{ piece.detail }}</small>
      </li>
    </ol>
    <p v-else class="token-note">还没有输入文字，所以这里没有切分结果。</p>
    <p class="token-note">␠ 表示空格，↵ 表示换行，⇥ 表示制表符。码点编号用 U+ 开头的十六进制写法显示；现在只需观察它们是不是同一个编号。</p>
    <template v-if="mode === 'real'">
      <p v-if="pieces.some(piece => piece.partial)" class="token-note">“部分字节”表示这一 token 单独解码时不足以组成完整字符。不是模型读坏了文字；把相关 token 一起解码才能还原。</p>
      <p>整体解码：<code>{{ visible(sample.decodedTogether) }}</code></p>
      <p v-if="sample.text !== sample.normalized" class="token-note">输入在分词前经过 NFC 规范化：这里的 e 加重音被组合为 é，所以码点形式发生了变化。</p>
    </template>
  </section>
</template>

<style scoped>
.token-explorer { margin: 28px 0; padding: 22px; border: 1px solid var(--vp-c-divider); border-radius: 12px; background: var(--vp-c-bg-soft); }
fieldset { border: 0; padding: 0; margin: 0 0 18px; display: flex; gap: 14px; flex-wrap: wrap; }
legend { font-weight: 600; margin-bottom: 14px; }
fieldset label { font-size: 14px; display: flex; align-items: center; gap: 5px; }
input { accent-color: var(--vp-c-brand-1); }
.input-label { display: block; font-size: 14px; margin-bottom: 7px; }
textarea, select { display: block; width: 100%; color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: 6px; padding: 10px; font: inherit; font-size: 16px; }
textarea { resize: vertical; }
.token-note { color: var(--vp-c-text-2); font-size: 13px; line-height: 1.8; margin: 12px 0 !important; }
.token-count { font-size: 14px; font-weight: 600; }
.token-pieces { list-style: none; display: flex; flex-wrap: wrap; gap: 8px; padding: 0 !important; }
.token-pieces li { margin: 0 !important; padding: 8px 11px; border: 1px solid var(--vp-c-divider); border-radius: 7px; background: var(--vp-c-bg); max-width: 100%; }
.token-pieces li.partial { border-style: dashed; }
.token-pieces span { display: block; font-size: 17px; white-space: pre-wrap; }
.token-pieces small { display: block; font-size: 11px; color: var(--vp-c-text-2); }
@media (max-width: 640px) { .token-explorer { padding: 16px; } }
</style>
