<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import summary from '../../diffusion-images.json'
import scores from '../../diffusion-scores.json'
import { describeFrame, compareTile, galleryRoot, examples } from '../utils/diffusion-previews.mjs'

const props = defineProps({ paths: Array, localImage: String })
const example = ref(examples[0])
const items = computed(() => (props.paths || [galleryRoot+example.value.name]).map(p => describeFrame(p,summary)))
const frame = computed(() => items.value[0])
const picture = computed(() => props.paths ? props.localImage : withBase('/'+frame.value.path))
const suggested = examples.find(e => galleryRoot+e.name === frame.value.path)
const tile = ref(suggested?.tile ?? 0)
const result = computed(() => compareTile(frame.value,tile.value,summary,scores))
function choose(item) {
  example.value = item
  tile.value = item.tile
}
const request = computed(() => frame.value.condition.label.split('、'))
const named = computed(() => frame.value.archives.map(i => summary.archives[i].name).join(' 或 '))
</script>

<template>
  <section class="diffusion-read" data-diffusion-read :data-kind="frame.kind" aria-label="从图片找到实验数组">
    <template v-if="frame.kind === 'strip'">
      <div v-if="!paths" class="examples" role="group" aria-label="切换观察重点">
        <button v-for="item in examples" :key="item.name" type="button"
          :aria-pressed="example.name === item.name" @click="choose(item)">{{ item.title }}</button>
      </div>
      <div class="request"><strong>请在{{ request[2] }}角画{{ request[0] }}{{ request[1] }}</strong>
        <span>{{ frame.route }} · {{ frame.job.startsWith('Z-') ? '初始去噪器 · ' : '' }}{{ frame.steps }} 步 · 引导 {{ frame.guidance }} · 采样种子 {{ frame.seed }}</span>
      </div>
      <p v-if="!picture">只用摘要也能逐槽查分。若要同时看图，可切到“选择文件”打开手里的 PNG。</p>
      <div class="tiles" role="group" aria-label="选择输出槽">
        <button v-for="n in 4" :key="n" type="button" :aria-pressed="n-1 === tile"
          :aria-label="'检查第 ' + (frame.start+n-1) + ' 槽'" @click="tile=n-1">
          <span v-if="picture" class="crop" aria-hidden="true"><img class="no-viewer" :src="picture" alt=""
            :style="{ left: ((1-n)*100)+'%' }"></span>
          <b>{{ frame.start+n-1 }}</b>
        </button>
      </div>
      <div role="status" aria-atomic="true" class="comparison">
        <strong>第 {{ result.slot }} 槽 · {{ result.tied ? '最近距离出现并列' : result.changed ? '最近模板变了' : '最近模板相同' }}</strong>
        <div class="pair">
          <div v-for="(value,i) in result.options" :key="i" class="reading">
            <div class="label">{{ i ? 'PNG 像素' : '原始浮点输出' }}</div>
            <b>{{ value.label }}</b>
            <span class="digits">{{ value.distance.toFixed(8) }}</span>
            <small>{{ value.status === 'tie' ? '并列示例' : '第二近' }}　{{ value.other }}</small>
            <small class="digits">{{ value.next.toFixed(8) }}</small>
            <strong>{{ value.verdict }}</strong>
          </div>
        </div>
      </div>
      <p>距离越小越接近。模板名末尾是变体编号。接受半径约为 {{ summary.radius.toFixed(8) }}。判定用的是评分时的完整数值，距离并列时不接受。</p>
      <details>
        <summary>在实验包里找第 {{ result.slot }} 槽</summary>
        <p>打开 <code>{{ named }}</code>。从解压目录进入 <code>research/first-edition-review/part16-conditional-diffusion/</code>。</p>
        <p>在 <code>{{ frame.member }}</code> 中取 <code>first_four[{{ frame.index }}, {{ tile }}]</code>。对应评分在 <code>samples/{{ frame.job }}/{{ frame.condition.id }}/slots.jsonl</code> 第 {{ tile+1 }} 行。数组下标从 0 开始，文件行号从 1 开始。</p>
        <p>这是该条件 128 个槽中的前四个。若要重新找最近模板，还需 <code>conditional-ddim.zip</code> 中的 384 个模板。</p>
        <a :href="withBase('/'+frame.path)" download>保存四张图拼成的原始 PNG</a>
      </details>
    </template>
    <template v-else-if="frame.kind === 'chain'">
      <div class="chain">
        <img v-if="picture" class="no-viewer" :src="picture" alt="当前采样图">
        <div><strong>从图回到采样数组</strong>
          <p>起点种子 {{ frame.seed }}。在 <code>{{ named }}</code> 的 <code>research/first-edition-review/part16-c-native/samples/</code> 下查找。</p></div>
      </div>
      <div class="track" v-for="item in items" :key="item.path">
        <b>{{ item.purpose }}</b> · <code>{{ item.field }}</code>
        <div>{{ item.member }}</div>
      </div>
      <p v-if="items.length>1">这份图片有多个位置。要继续计算，请按当时的路线和步骤选数组。</p>
    </template>
    <template v-else-if="frame.kind === 'target'">
      <strong>请求模板 · {{ frame.condition.label }}</strong>
      <p>从 <code>{{ named }}</code> 的 <code>evaluation-library.npy</code> 读取下标 {{ frame.start }} 至 {{ frame.start+3 }} 的四张图，按顺序横向拼接。它们是给评分器作对照的模板。</p>
    </template>
    <template v-else>
      <strong>对照图 · 第 {{ frame.slot }} 槽</strong>
      <p v-if="frame.slot===2054">它是这个条件下的第七张。<code>{{ named }}</code> 提供对照图和评分，<code>first_four</code> 只存前四张。完整浮点输出的仓库路径见来源说明。</p>
      <p v-else>在 <code>{{ named }}</code> 找到 <code>step-example.npz</code>。模板是 <code>reference_uint8</code>，两种步数的浮点输出放在 <code>images_chw</code>。</p>
    </template>
    <a v-if="paths" class="jump" :href="withBase(frame.kind === 'chain' ? '/zh-cn/course/16-multimodal/image-diffusion#which-state' : '/zh-cn/course/16-multimodal/latent-image-generation#pixel-rounding')">看图像和数组怎样对应 →</a>
  </section>
</template>

<style scoped>
.diffusion-read { margin:1.1rem 0; min-width:0; padding:1rem; border:1px solid var(--vp-c-divider); border-radius:12px; color:var(--vp-c-text-1); background:var(--vp-c-bg-soft); overflow-wrap:anywhere; }
.diffusion-read p { margin:.55em 0; font-size:.91em; line-height:1.75; }
.examples,.request { display:flex; align-items:center; flex-wrap:wrap; gap:.5rem; margin-bottom:.8rem; }
.request { justify-content:space-between; line-height:1.6; }
.request span, .reading small { color:var(--vp-c-text-2); font-size:.83em; }
.diffusion-read button { color:inherit; padding:.4rem; background:var(--vp-c-bg); font:inherit; line-height:1.5; font-size:.87em; border:1px solid var(--vp-c-divider); border-radius:7px; cursor:pointer; }
.diffusion-read :is(button,summary):focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
.diffusion-read button[aria-pressed=true] { border-color:var(--vp-c-brand-1); color:var(--vp-c-brand-1); box-shadow:inset 0 0 0 1px; }
.diffusion-read button:hover { background:var(--vp-c-brand-soft); }
.tiles { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.5rem; }
.tiles button { min-width:0; font-variant-numeric:tabular-nums; }
.crop { display:block; aspect-ratio:1; position:relative; overflow:hidden; margin-bottom:.25rem; }
.diffusion-read .crop img { width:400%; max-width:none; height:100%; top:0; position:absolute; margin:0; border-radius:0; pointer-events:none; }
.diffusion-read img { image-rendering:pixelated; }
.comparison { margin-top:1em; line-height:1.55; }
.pair { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr)); gap:.65rem; margin-top:.5rem; }
.reading { display:grid; background:var(--vp-c-bg); border-left:3px solid var(--vp-c-text-3); padding:.7rem; gap:.14rem; font-size:.94em; }
.reading + .reading { border-color:var(--vp-c-brand-1); }
.label { font-size:.84em; color:var(--vp-c-text-2); }
.digits { font-family:var(--vp-font-family-mono); font-variant-numeric:tabular-nums; }
.reading span { font-size:1.12em; margin-bottom:.15em; }
.reading strong { margin-top:.35em; }
.chain { display:flex; align-items:flex-start; gap:1em; flex-wrap:wrap; }
.chain div { flex:1 1 12rem; }
.chain img { width:5.5rem; }
.track { margin-top:.5rem; padding:.6em; background:var(--vp-c-bg); }
.track div { font:.86em/1.7 var(--vp-font-family-mono); }
.diffusion-read summary, .jump { cursor:pointer; color:var(--vp-c-brand-1); font-weight:600; }
.jump { display:inline-block; margin-top:.5rem; }
@media(max-width:450px) {
  .diffusion-read { padding:.65rem; }
  .tiles { gap:.3rem; }
  .tiles button { padding:.25rem .1rem; font-size:.8em; }
}
</style>
