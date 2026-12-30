<script setup>
import { computed, ref, watch } from 'vue'
import { withBase } from 'vitepress'
import SignalDeltas from './SignalDeltas.vue'
import WordEdits from './WordEdits.vue'
import results from '../../../../research/first-edition-review/part16-audio-record/lesson.json'

defineProps({ mode: { type: String, required: true } })
const pairId = ref(0)
const pair = computed(() => results.signal[pairId.value])
const names = {
 tone_1k_16k:'1 kHz 原音', relabel_8k:'同一载荷改标 8 kHz', phase_negative:'波形取负',
 alias_3k_8k:'以 8 kHz 采样的 3 kHz 音', alias_5k_8k:'以 8 kHz 采样的 5 kHz 音',
 low_then_high:'先低后高', high_then_low:'先高后低', stereo_opposed:'左右声道反相',
 mono_mean:'两声道等权平均', silence:'静音'
}
const labels={original:'原音 16 kHz',resampled:'真正重采样到 8 kHz',relabelled:'只把文件头改为 8 kHz',silence:'等长静音', 'silence-gated':'等长静音，加 Whisper 跳过规则'}
const itemId=ref(results.english[0].id), condition=ref('original'), frame=ref(0)
const item=computed(()=>results.english.find(r=>r.id===itemId.value))
const current=computed(()=>item.value.conditions[condition.value])
watch([itemId,condition],()=>{frame.value=0},{flush:'sync'})
const activeRun=computed(()=>current.value.ctc.runs.find(([start,end])=>frame.value>=start && frame.value<end))
const tokenName=t=>t==='<pad>'?'blank':t==='|'?'词边界':t
const stopOthers=event=>{
  for(const a of document.querySelectorAll('audio')) if(a!==event.target && !a.paused)a.pause()
}
const raw=text=>text.length?text:'（空输出）'
const rate=s=>s.N ? s.distance+' / '+s.N : s.I+' 次插入，参考为空'
</script>

<template>
  <section v-if="mode==='signal'" class="audio-pair" aria-label="编码器输入对照">
    <label>两段声音<select v-model="pairId"><option v-for="(p,i) in results.signal" :key="i" :value="i">{{ names[p.left] }} · {{ names[p.right] }}</option></select></label>
    <div class="players"><figure v-for="key in [pair.left,pair.right]" :key="key">
      <figcaption>{{ names[key] }}</figcaption>
      <audio controls preload="none" :src="withBase('/labs/104-audio/'+key+'.wav')" :aria-label="names[key]" @play="stopOthers" />
    </figure></div>
    <table><thead><tr><th scope="col">比较的位置</th><th scope="col">位置数</th><th scope="col">逐元素平均绝对差</th></tr></thead>
      <tbody><tr><td>log-Mel</td><td>{{ pair.mel_frames }}</td><td>{{ pair.mel_mean_abs.toFixed(5) }}</td></tr>
      <tr><td>末层声音编码</td><td>{{ pair.positions }}</td><td>{{ pair.encoder_mean_abs.toFixed(5) }}</td></tr></tbody>
    </table>
    <SignalDeltas :left="pair.left" :right="pair.right" />
  </section>
  <section v-else class="speech-reading" aria-label="朗读与实测转写">
    <div class="selectors">
      <label>朗读片段<select v-model="itemId"><option v-for="s in results.english" :key="s.id" :value="s.id">{{ s.title }} · {{ s.reader }}</option></select></label>
      <label>声音条件<select v-model="condition"><option v-for="(text,key) in labels" :key="key" :value="key">{{ text }}</option></select></label>
    </div>
    <figure v-if="current.audio">
      <figcaption>{{ current.audio.rate }} Hz · {{ current.audio.samples }} 个样本 · {{ current.audio.seconds.toFixed(3) }} 秒</figcaption>
      <audio :key="current.audio.file" controls preload="none" :src="withBase('/labs/clock-asr-samples/'+current.audio.file)" aria-label="所选朗读片段" @play="stopOthers" />
    </figure>
    <p v-else>输入为 {{ (current.whisper.samples/16000).toFixed(3) }} 秒全零样本。</p>
    <details><summary>查看评分参考</summary><p>{{ current.audio ? item.reference : '（静音，没有参考词）' }}</p></details>
    <table><thead><tr><th scope="col">识别器</th><th scope="col">原始转写</th><th scope="col">规范化词错误</th></tr></thead>
      <tbody><tr><td>Whisper tiny</td><td class="transcript">{{ raw(current.whisper.raw) }}</td><td>{{ rate(current.whisper.scores.normalized) }}</td></tr>
      <tr><td>wav2vec 2.0 CTC</td><td class="transcript">{{ raw(current.ctc.text) }}</td><td>{{ rate(current.ctc.score) }}</td></tr></tbody>
    </table>
    <WordEdits :sample="item.id" :condition="condition" />
    <label>查看 CTC 帧（从 0 数）
      <input v-model.number="frame" type="range" min="0" :max="current.ctc.frames-1" step="1">
    </label>
    <p class="frame-value">第 {{ frame }} 帧的最大值对应 {{ tokenName(activeRun[2]) }}，连续区间为 [{{ activeRun[0] }}, {{ activeRun[1] }})。共 {{ current.ctc.frames }} 帧，其中 {{ current.ctc.blanks }} 帧的最大值为 blank。</p>
    <p class="credit">录音来自 LibriSpeech test-clean，朗读者 {{ item.reader }}。原录音已转为 WAV，条件变换见上方标签。<a :href="withBase('/labs/clock-asr-samples/CREDITS.txt')">来源与 CC BY 4.0 署名</a></p>
  </section>
</template>

<style scoped>
.speech-reading select { font-size:1em; min-width:0; min-height:44px; text-overflow:ellipsis; }
.speech-reading { container-type:inline-size; }
@container (max-width:34em) {
  .speech-reading table,.speech-reading tbody { display:block; width:100%; }
  .speech-reading thead { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
  .speech-reading tbody tr { display:block; margin:.6em 0; border:1px solid var(--vp-c-divider); }
  .speech-reading tbody td { display:block; padding:.45em; border:none; overflow-wrap:anywhere; }
  .speech-reading tbody td:first-child { font-weight:600; }
  .speech-reading tbody td:last-child::before { content:"规范化词错误 "; }
}
.selectors,.players { display:flex; align-items:start; flex-wrap:wrap; gap:.8rem 1.2rem; }
label { display:grid; grid-template-columns:minmax(0,1fr); min-width:0; gap:.25rem; max-width:100%; font-weight:600; }
select { max-width:100%; padding:.4rem; border:1px solid var(--vp-c-divider); border-radius:5px; color:var(--vp-c-text-1); background:var(--vp-c-bg-soft); }
figure { margin:1rem 0 .6rem; max-width:100%; }
audio { width:min(18rem,100%); display:block; }
figcaption,.credit { color:var(--vp-c-text-2); font-size:.85rem; }
.transcript { white-space:pre-wrap; overflow-wrap:anywhere; }
input[type=range] { width:min(100%,32rem); }
</style>
