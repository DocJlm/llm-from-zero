<script setup>
import { computed, ref } from 'vue'
import example from '../data/speaker-splits.json'

const seed = ref(1337)
const bySpeaker = ref(false)
const mode = computed(() => bySpeaker.value ? 'by_speaker' : 'by_utterance')
const split = computed(() => example.runs[seed.value][mode.value])
const valid = computed(() => new Set(split.value.validation.ids))
const rows = [...new Set(example.clips.map(c => c.person))].map(person => ({
  person, clips: example.clips.filter(c => c.person === person)
}))
const people = computed(() => rows.filter(row => row.clips.some(c => valid.value.has(c.id))
  && row.clips.some(c => !valid.value.has(c.id))).map(row => row.person))
const assigned = computed(() => split.value.validation)
const label = clip => `第 ${clip.person} 人，第 ${clip.chapter} 章第 ${clip.line} 句，${clip.frames} 帧，${valid.value.has(clip.id) ? '验证' : '训练'}`
</script>

<template>
  <section class="voices" aria-label="十句朗读的划分">
    <div class="toolbar">
      <div class="pair" role="group" aria-label="划分单位">
        <button type="button" :aria-pressed="!bySpeaker" @click="bySpeaker = false">按句分</button>
        <button type="button" :aria-pressed="bySpeaker" @click="bySpeaker = true">按人分</button>
      </div>
      <button class="shuffle" type="button" @click="seed = seed === 1337 ? 0 : 1337">
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none"
             stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3 6h2c5 0 8 12 13 12h3m-3-3 3 3-3 3M3 18h2c2 0 3.5-1.8 5-4m4-5c1.3-1.7 2.7-3 4-3h3m-3-3 3 3-3 3" />
        </svg>
        换个顺序
      </button>
    </div>
    <div class="legend">
      <span class="train-key">训 · 训练</span>
      <span class="valid-key">验 · 验证</span>
      <span class="seed">种子 {{ seed }}</span>
    </div>
    <div class="matrix">
      <div v-for="row in rows" :key="row.person" class="speaker">
        <span class="who">{{ row.person }} 号</span>
        <div v-for="clip in row.clips" :key="clip.id" class="clip" role="img"
             :class="{valid:valid.has(clip.id)}" :data-clip="clip.id"
             :aria-label="label(clip)" :title="label(clip)">
          <span>{{ valid.has(clip.id) ? '验' : '训' }} {{ clip.frames }} 帧</span>
          <span class="ticks" aria-hidden="true">
            <i v-for="n in clip.frames" :key="n"></i>
          </span>
        </div>
      </div>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <b>验证集有 {{ assigned.utterances }} 句，来自 {{ assigned.speakers }} 人，共 {{ assigned.frames }} 帧。</b>
      <span v-if="people.length">{{ people.join('、') }} 号在训练集里也出现过，涉及 {{ split.known_speaker_utterances }} 句验证语音。</span>
      <span v-else>验证集中的说话人都没在训练集中出现过。</span>
    </div>
  </section>
</template>

<style scoped>
.voices {
  --ink: #195b50; --light: #e3f3ef; --accent: #8f3912; --warm: #ffefdd;
  --line: var(--vp-c-divider);
  border: 1px solid var(--line); border-radius: 12px; margin: 1.5rem 0;
  background: var(--vp-c-bg); container-type: inline-size;
  line-height: 1.5; font-variant-numeric: tabular-nums;
}
:global(.dark) .voices {
  --ink: #a0e4d5; --light: #153a34; --accent: #ffc69d; --warm: #492d1f;
}
.toolbar,.legend,.pair,.shuffle { display: flex; align-items: center; flex-wrap: wrap; }
.toolbar,.legend { padding-inline: 1em; gap: .55em; }
.toolbar { padding-block: .9em; justify-content: space-between; }
.pair { padding: 3px; gap: 3px; border-radius: 9px; background: var(--vp-c-bg-soft); }
button {
  min-height: 44px; padding: .4em .95em; font: inherit; line-height: 1.35;
  border-radius: 7px; font-weight: 600; cursor: pointer;
}
button:hover { box-shadow: inset 0 0 0 1px var(--ink); }
button:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }
button[aria-pressed="true"] { color: var(--vp-c-bg); background: var(--ink); }
.shuffle { gap: .35em; color: var(--ink); justify-content: center; }
.legend { color: var(--vp-c-text-2); gap: .3em .95em; }
.legend span { font-size: .86em; }
.train-key { color: var(--ink); }
.valid-key { color: var(--accent); }
.seed { margin-inline-start: auto; }
.matrix { padding: .4em 1em .65em; }
.speaker {
  border-top: 1px solid var(--line); padding: .42em 0; align-items: center;
  display: grid; grid-template-columns: 3em repeat(3,minmax(0,1fr)); gap: .5em;
}
.who { font-weight: 600; }
.clip {
  display: grid; gap: .32em; padding: .36em .5em .5em;
  font-weight: 600; font-size: .88em; line-height: 1.45;
  background: var(--light); color: var(--ink); border-radius: 6px;
}
.clip.valid { background: var(--warm); color: var(--accent); }
.ticks { display: grid; grid-template-columns: repeat(8,1fr); gap: 2px; }
.ticks i { background: currentColor; border-radius: 1px; height: .42em; }
.result { padding: .8em 1em; border-top: 1px solid var(--line); }
.result span { display: block; margin-top: .2em; font-size: .93em; }
@media (prefers-reduced-motion: no-preference) {
  .clip { transition: background-color .18s, color .18s; }
}
@container (max-width: 24em) {
  .toolbar,.legend,.matrix,.result { padding-inline: .6em; }
  .toolbar { padding-block: .56em; }
  .legend { gap: .33em .65em; }
  .speaker { grid-template-columns: 2.5em repeat(3,minmax(0,1fr)); gap: .3em; }
  .clip { font-size: .83em; padding-inline: .24em; text-align: center; }
  .ticks { gap: 1px; }
  .who { font-size: .88em; }
  button { padding-inline: .5em; }
}
@container (max-width: 16em) {
  .toolbar { gap: .2em; }
  .pair, .shuffle { width: 100%; }
  .pair button { flex: 1; }
  .speaker { grid-template-columns: 2em repeat(3,minmax(0,1fr)); gap: .2em; }
  .who { font-size: .8em; }
  .clip { font-size: .76em; }
}
</style>
