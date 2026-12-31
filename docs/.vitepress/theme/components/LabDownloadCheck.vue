<script setup>
import { computed, nextTick, onBeforeUnmount, ref, shallowRef } from 'vue'
import { withBase } from 'vitepress'
import { data as downloads } from '../data/lab-downloads.data.js'
import { data as media } from '../data/media-index.data.js'
import { lookupMaterial } from '../utils/media-index.mjs'
import { galleryRoot, chainRoot } from '../utils/diffusion-previews.mjs'
import MediaSources from './MediaSources.vue'
import { fileSHA256, MAX_FILE_BYTES, recordedPath, noticeScope, tensorFiles, archivedLicense } from '../utils/lab-downloads.mjs'

const mode = ref('file')
const preview = ref('')
const samples = [
  ['表格图', 'images/resolution/P1.png'],
  ['分组检索图', 'labs/133-index-pool/gate-results.svg'],
  ['训练损失图', 'images/training/first-lm-loss.svg'],
  ['采样四连图', 'labs/conditional-ddim/S-KL-101-n16-s1-r11-c0s1p0.png'],
  ['扩散末图', 'labs/cifar-chains/ddim100-0-final.png'],
  ['混叠信号', 'labs/104-audio/alias_3k_8k.wav']
].map(([label, path]) => ({
  label,
  hash: Object.keys(media.index).find(hash => media.index[hash].paths.includes(path))
}))
samples.push({label: '检查点包', hash: downloads.find(p => p.name === 'checkpoint-selection.zip').hash})
const entered = ref('')
const selected = ref('')
const running = ref(false)
const warning = ref('')
const result = shallowRef(null)
const picker = ref(null)
const field = ref(null)
const example = computed(() => recordedPath(result.value))
const files = computed(() => tensorFiles(result.value))
const source = computed(() => result.value?.pkg || result.value?.sameName)
const scope = computed(() => noticeScope(result.value))
const oldLicense = computed(() => archivedLicense(result.value))
const memberLabel = computed(() => {
  if (result.value?.kind !== 'member') return ''
  if (!result.value.name.endsWith('.whl')) return '匹配包内文件'
  return source.value.name === 'assistant-workbook.zip'
    ? '第十五编 · 学习助手安装文件' : '第十六编 · 证据笔记安装文件'
})
const titles = {
  media: '匹配网页素材',
  current: '与现用 ZIP 一致',
  original: '匹配路径修订前的原包',
  retired: '匹配历史版本',
  unknown: '清单中没有这个摘要'
}
let sequence = 0
const localImage = ref('')
function releasePreview() {
  if (localImage.value) URL.revokeObjectURL(localImage.value)
  localImage.value = ''
}
onBeforeUnmount(() => { sequence++; releasePreview() })

function reset() {
  releasePreview()
  sequence++
  preview.value = ''
  selected.value = ''
  entered.value = ''
  result.value = null
  warning.value = ''
  running.value = false
}
function showSample(item) {
  reset()
  preview.value = item.label
  result.value = lookupMaterial(downloads,media,item.hash)
}
function switchMode(next) {
  if (mode.value === next) return
  reset()
  mode.value = next
  if (next === 'hash') nextTick(() => field.value?.focus())
}
function clear() {
  reset()
  nextTick(() => (mode.value === 'hash' ? field : picker).value?.focus())
}
function submitHash() {
  const record = lookupMaterial(downloads,media,entered.value)
  if (record.kind === 'invalid') {
    warning.value = '请粘贴完整的 64 位 SHA-256，只保留数字和字母 A 到 F。'
    field.value?.focus()
    return
  }
  warning.value = ''
  result.value = record
}
async function checkFile(files) {
  if (!files.length) return
  const file = files[0], many = files.length > 1
  if (picker.value) picker.value.value = ''
  reset()
  if (many) {
    warning.value = '一次只核对一个文件。'
    return
  }
  selected.value = file.name
  if (file.size > MAX_FILE_BYTES) {
    warning.value = '文件超过 80 MiB。请用下方命令算出摘要，再选择「粘贴摘要」。'
    return
  }
  const current = sequence
  running.value = true
  try {
    const hash = await fileSHA256(file)
    if (current !== sequence) return
    if (!hash) {
      warning.value = '当前浏览器无法计算摘要。请用下方命令计算，再选择「粘贴摘要」。'
      return
    }
    const found = lookupMaterial(downloads,media,hash,file.name)
    if (found.kind === 'media' && found.groups.some(group => {
      const path = group.paths[0]
      return path.startsWith(galleryRoot) || path.startsWith(chainRoot)
    })) {
      // Only a known PNG can reach the image decoder. Do not use the user-provided MIME type.
      localImage.value = URL.createObjectURL(file.slice(0, file.size, 'image/png'))
    }
    result.value = found
  } catch {
    if (current === sequence) warning.value = '没有读完文件。请重新选择，或改用下方命令核对。'
  } finally {
    if (current === sequence) running.value = false
  }
}
</script>

<template>
  <section class="archive-check" aria-label="核对下载文件">
    <div class="mode" role="group" aria-label="核对方式">
      <button type="button" :aria-pressed="mode==='file'" @click="switchMode('file')">选择文件</button>
      <button type="button" :aria-pressed="mode==='hash'" @click="switchMode('hash')">粘贴摘要</button>
      <button v-if="result || warning || selected || entered" type="button" class="reset" @click="clear">清空</button>
    </div>

    <label v-if="mode==='file'" class="pick" @dragover.prevent @drop.prevent="checkFile($event.dataTransfer.files)">
      <input ref="picker" type="file" aria-label="选择要核对的下载文件" aria-describedby="zip-privacy"
        @change="checkFile($event.target.files)" />
      <svg viewBox="0 0 36 40" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"
        stroke-linecap="round" aria-hidden="true">
        <path d="M20 36H6a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3h13l9 9v6M19 3v9h9M10 15h4M10 21h8M10 27h5"/>
        <circle cx="26" cy="27" r="7"/><path d="m31 32 4 5"/>
      </svg>
      <span><strong>{{ selected || '点此选择，或拖入文件' }}</strong>
        <small id="zip-privacy">在本机核对，不上传文件。{{ selected ? '可点此重新选择。' : '可核对 ZIP、安装文件和网页素材。' }}</small>
      </span>
    </label>
    <form v-else @submit.prevent="submitHash">
      <label for="zip-sha">完整的 SHA-256 摘要</label>
      <textarea id="zip-sha" ref="field" v-model="entered" rows="3" spellcheck="false" autocomplete="off"
        autocapitalize="off" :aria-invalid="!!warning" aria-describedby="zip-status"
        placeholder="粘贴 64 个字符" @input="warning=''; result=null" @keydown.enter.prevent="submitHash"></textarea>
      <button type="submit" class="check">核对摘要</button>
    </form>

    <div v-if="mode==='file' && !selected && !running && !warning" class="samples" role="group" aria-label="免下载示例">
      <span>先看书中示例</span>
      <button type="button" v-for="item in samples" :key="item.hash"
        :aria-pressed="preview===item.label" @click="showSample(item)">{{ item.label }}</button>
    </div>
    <div id="zip-status" role="status" aria-live="polite" aria-atomic="true">
      <div v-if="running" class="hint">正在计算 SHA-256…</div>
      <div v-else-if="warning" class="hint warn">{{ warning }}</div>
      <div v-else-if="result" class="identity" :class="result.kind">
        <strong class="verdict">{{ preview ? '示例 · ' + preview : memberLabel || titles[result.kind] }}</strong>
        <div v-if="preview">这是教材登记的结果，未读取你的文件。</div>
        <div v-if="result.kind==='media'">
          {{ result.bytes }} 字节 · 找到 {{ result.count }} 个网页文件位置
          <div v-if="result.renamed">文件名有变，内容仍然相同。</div>
        </div>
        <div v-else-if="result.renamed">所选文件名与记录不同。清单中叫 <span class="filename">{{ result.name }}</span>。</div>
        <div v-else-if="result.name && !selected && !result.member" class="filename">{{ result.name }}</div>
        <template v-if="result.kind==='member'">
          <div>来自 <b>{{ source.name }}</b></div>
          <div v-if="result.member.path !== selected">包内位置 <span class="filename">{{ result.member.path }}</span></div>
          <div v-if="source.browserMember">保留这份文件时，也请保留
            <a :href="withBase('/notices/browser-MIT.txt')" download="browser-MIT.txt">浏览器代码许可</a>。
            它在外层包的 <span class="filename">{{ source.browserMember }}</span>。
          </div>
          <div v-if="result.member.retired">这份文件也曾单独提供。单独下载时请查 {{ result.member.retired }}。</div>
        </template>
        <div v-if="result.kind==='unknown'">
          <template v-if="source">文件名相同，但内容与现用包不一致。</template>
          请确认选中的是下载原件。重新打包也会改变摘要。
        </div>
        <div v-if="result.kind==='retired' && source.beforeNotice===result.hash">
          这份旧包只缺来源说明，实验内容与现用版相同。请把<a :href="withBase('/notices/THIRD_PARTY_NOTICES.txt')"
            download="THIRD_PARTY_NOTICES.md">来源与修改说明</a>保存在解压后的 <span class="filename">BOOK-LICENSE.txt</span> 旁边。
        </div>
        <div v-else-if="result.kind==='retired' && source.beforeBrowser===result.hash">
          这份旧包里的安装文件与现用版相同。可单独保存<a :href="withBase('/notices/browser-MIT.txt')"
            download="browser-MIT.txt">浏览器代码许可</a>，和安装文件放在一起。原 ZIP 和包内清单请照旧保留。
        </div>
        <div v-else-if="result.kind==='retired'">现用包为 {{ source.name }}。请回实验页核对版本和用法。</div>
        <div v-if="oldLicense" class="archive-notice">
          解压后，<span class="filename">{{ oldLicense }}</span> 里的链接指向同目录的
          <span class="filename">THIRD_PARTY_NOTICES.md</span>。这份 ZIP 没有附上该文件。
          <span v-if="result.kind==='member'">外层 ZIP 已附这份说明。若只保留了内层包，</span>
          <span v-else>若手头没有这份说明，</span>可以<a :href="withBase('/notices/THIRD_PARTY_NOTICES.txt')"
            download="THIRD_PARTY_NOTICES.md">下载与这版配套的来源与修改说明</a>，放在许可文件旁。请保留原 ZIP，不要覆盖已有的同名文件。
        </div>
        <div v-if="result.kind==='original'">同名现用包的摘要已经改变。请先看<a href="#lab-package-revisions">版本说明</a>。</div>
      </div>
    </div>
    <div v-if="result" class="record">
      <div class="digest"><b>SHA-256</b><span>{{ result.hash }}</span></div>
      <div v-if="source && ['unknown','original','retired'].includes(result.kind)" class="digest">
        <b>现用 ZIP 的 SHA-256</b><span>{{ source.hash }}</span>
      </div>
      <MediaSources v-if="result.kind==='media'" :key="result.hash" :material="result"
        :local-image="localImage || media.embedded[result.hash]" />
      <template v-else-if="source">
        <a class="guide" :href="withBase(source.lesson.link)">{{ source.lesson.title }}<span aria-hidden="true"> →</span></a>
        <aside v-if="files" class="path-hint file-counts" aria-label="包内文件计数">
          <strong>按文件后缀查到 {{ files.total }} 处</strong>
          <dl>
            <div v-for="(n, ext) in files.formats" :key="ext"><dt>{{ ext }}</dt><dd>{{ n }} 个</dd></div>
          </dl>
          <div v-if="files.nested">其中 {{ files.nested }} 处在内层压缩包里。</div>
          <div v-if="files.distinct < files.total">把内容相同的文件只算一次，剩 {{ files.distinct }} 份。</div>
          <div v-if="source.name === 'checkpoint-selection.zip'">10 个训练检查点，每个另存 288 份验证输出。要挑训练进度，看 train 目录。</div>
          <div v-else-if="source.name === 'capability-project-v2.zip'">其中 unmarked.pt 故意缺少配套记录，用来检查恢复程序会不会拒绝它。</div>
          <div v-else-if="source.name === 'assistant-workbook.zip'">Lab94 有 35 份输入，Lab95 有 42 份材料和 10 份异常样例。内层的 n35-response.bin 保存了一份网络响应。</div>
          <div v-else>同一种后缀可以用来保存不同的东西。判断用途还得看对应实验。</div>
          <a href="#count-files">为什么文件数和模型数不同？</a>
        </aside>
        <aside v-if="example" class="path-hint" aria-label="解压后的路径说明">
          <strong>报告里的目录和你的不同？</strong>
          <div class="member-path">{{ example.member }}</div>
          <span class="field-name">{{ example.field }}</span>
          {{ example.message }}
          <a href="#recorded-paths">怎样分清旧记录和新命令</a>
        </aside>
        <details :key="result.hash">
          <summary>{{ scope === 'comparison' ? '查看现用包的说明' : '查来源与许可位置' }}</summary>
          <div v-if="scope === 'comparison'" class="note">以下说明只对应现用的 {{ source.name }}，不能据此确定所查文件的内容和使用范围。</div>
          <div v-if="result.member?.notice" class="note">内部说明见 {{ result.member.notice }}。</div>
          <div v-if="scope === 'member'" class="note">以下是外层 {{ source.name }} 的说明。</div>
          <div v-for="note in source.notes" :key="note" class="note">{{ note }}</div>
          <div v-if="scope === 'source'" class="note"><a href="#pack-contents">哪些包带权重，哪些包能重算评分？</a></div>
          <div class="note">请对照原文确认各份材料的使用范围。<a href="#lab-package-notices">来源与补充文件</a></div>
        </details>
      </template>
      <a v-else :href="withBase('/labs/archive-checksums.txt')">查看现用 ZIP 校验总表</a>
    </div>
  </section>
</template>

<style scoped>
.archive-check {
  --accent: var(--vp-c-brand-1);
  --ink: var(--vp-c-text-1);
  --edge: var(--vp-c-divider);
  --match: #126345;
  --caution: #924311;
  margin: 20px 0 25px;
  padding: clamp(12px,3vw,19px);
  border: 1px solid var(--edge);
  border-radius: 14px;
  background: var(--vp-c-bg);
  overflow-wrap: anywhere;
  line-height: 1.65;
  container-type: inline-size;
}
.mode { display: flex; gap: 1.25em; margin-bottom: 15px; border-bottom: 1px solid var(--edge); }
button { font: inherit; font-weight: 600; min-height: 44px; color: var(--accent); cursor: pointer; }
.mode button { font-size: .93em; color: var(--vp-c-text-2); text-align: left; border-bottom: 3px solid transparent; margin-bottom: -1px; }
.mode button[aria-pressed="true"] { color: var(--accent); border-color: currentColor; }
.pick {
  position: relative;
  display: flex;
  gap: .92em;
  align-items: center;
  border: 1px dashed var(--accent);
  background: color-mix(in srgb, var(--accent) 5%, var(--vp-c-bg));
  padding: 1.05em;
  border-radius: 9px;
  cursor: pointer;
}
.pick:hover, .pick:focus-within { background: color-mix(in srgb, var(--accent) 9%, var(--vp-c-bg)); }
.pick:focus-within { outline: 2px solid var(--accent); outline-offset: 3px; }
.pick input { position: absolute; inset: 0; opacity: 0; width: 100%; height: 100%; cursor: pointer; }
.pick svg { width: 2em; flex: none; color: var(--accent); }
.pick span, form { min-width: 0; }
.pick strong, .filename { color: var(--ink); }
.pick small { display: block; font-size: .84em; line-height: 1.55; color: var(--vp-c-text-2); margin-top: .28em; }
textarea, .filename, .digest span { font: .9em/1.6 var(--vp-font-family-mono); }
textarea {
  display: block;
  width: 100%;
  border: 1px solid var(--vp-c-text-2);
  border-radius: 7px;
  padding: .6em;
  margin: 6px 0 10px;
  color: var(--ink);
  background: var(--vp-c-bg);
  overflow-wrap: anywhere;
  resize: vertical;
}
.check { background: #075eaf; color: white; border-radius: 7px; padding: .3em 1em; }
.check:hover { background: #044c91; }
.identity,.hint,.record { margin-top: 16px; }
.identity { border-left: 3px solid currentColor; padding-left: .8em; color: var(--accent); }
.samples { display: flex; flex-wrap: wrap; align-items: center; gap: .25em .55em; margin: .65em 0; }
.samples span { font-size: .9em; color: var(--vp-c-text-2); }
.samples button { padding: .25em .75em; border-radius: .45em; background: var(--vp-c-bg-soft); font-size: .92em; }
.samples button[aria-pressed="true"] { color: var(--vp-c-bg); background: var(--accent); }
.samples button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
@container (max-width: 22em) {
  .samples span { flex-basis: 100%; }
  .samples button { flex: 1 0 auto; }
}
.identity.current, .identity.media { color: var(--match); }
.identity.unknown,.identity.retired,.warn { color: var(--caution); }
:global(.dark .archive-check) { --match: #70ddaf; --caution: #ffb576; }
.identity div { margin-top: 5px; color: var(--ink); }
.digest { margin: 10px 0; }
.digest b { display: block; font-size: .8em; color: var(--vp-c-text-2); }
.digest span { display: block; user-select: all; word-break: break-all; max-width: 32.4ch; }
.guide { display: inline-block; margin: 3px 0; }
.archive-check details { padding: .5em .8em; border-radius: 8px; margin-top: .75em; font-size: .92em; }
.archive-check summary { line-height: 1.65; padding: .35em 0; }
.note { font-size: .95em; margin-top: .55em; white-space: pre-wrap; }
.path-hint {
  margin-top: .85em;
  padding: .85em 1em;
  border-left: 3px solid var(--accent);
  border-radius: 0 .5em .5em 0;
  color: var(--ink);
  background: var(--vp-c-bg-soft);
  font-size: .95em;
}
.path-hint strong, .path-hint a { display: block; }
.file-counts dl { display: flex; flex-wrap: wrap; gap: .3em 1.2em; margin: .5em 0; }
.file-counts dl div { display: flex; align-items: baseline; gap: .45em; flex-wrap: wrap; min-width: 0; }
.file-counts dt { font: .94em var(--vp-font-family-mono); overflow-wrap: anywhere; }
.file-counts dd { margin: 0; font-weight: 600; color: var(--accent); font-variant-numeric: tabular-nums; }
.file-counts { overflow-wrap: anywhere; }
.path-hint a { margin-top: .45em; width: fit-content; }
.member-path, .field-name {
  font: .9em/1.6 var(--vp-font-family-mono);
  user-select: all;
  overflow-wrap: anywhere;
}
.member-path { margin: .45em 0; color: var(--vp-c-text-2); }
.field-name {
  background: var(--vp-c-bg);
  color: var(--accent);
  border: 1px solid var(--edge);
  border-radius: .3em;
  padding: .08em .36em;
  margin-right: .24em;
}
.reset { margin-left: auto; font-size: .91em; min-width: 44px; }
@container (max-width: 19em) {
  .digest span { max-width: 16.4ch; }
  .pick { align-items: flex-start; flex-direction: column; padding: .8em; gap: .55em; }
  .pick svg { width: 1.55em; }
  .mode { gap: .8em; }
}
</style>
