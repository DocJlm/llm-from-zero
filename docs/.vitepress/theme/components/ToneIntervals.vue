<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import data from '../data/study-controls.json'

const index=ref(0)
const clip=computed(()=>data.clips[index.value])
const tracks=computed(()=>[
  { key:'low', label:'左声道 · 低音', spans:clip.value.low },
  { key:'high', label:'右声道 · 高音', spans:clip.value.high },
  { key:'both', label:'两边同时响', spans:clip.value.both }
])
function bounds(pair){
  return {left:pair[0]/15+'%',width:(pair[1]-pair[0])/15+'%'}
}
</script>

<template>
  <section class="study" aria-label="两段提示音共响了多久">
    <div class="tools">
      <label>选择录音
        <select v-model.number="index">
          <option v-for="(c,i) in data.clips" :key="c.clip" :value="i">片段 {{c.clip}}</option>
        </select>
      </label>
      <span class="quiet">1.5 秒 · 双声道</span>
    </div>
    <audio controls preload="metadata" :key="clip.clip" :src="withBase('/labs/study-controls/'+clip.clip+'.wav')"
           :aria-label="'播放提示音 '+clip.clip"></audio>
    <div aria-live="polite" aria-atomic="true">
      <div class="axes quiet" aria-hidden="true"><span>0</span><span>500</span><span>1000</span><span>1500</span></div>
      <div v-for="track in tracks" :key="track.key" class="track" :class="track.key">
        <div class="rail" aria-hidden="true">
          <i v-for="pair in track.spans" :key="pair[0]" :style="bounds(pair)"></i>
        </div>
        <div class="kv"><strong>{{track.label}}</strong>
          <span class="quiet">{{track.spans.length ? track.spans.map(([a,b])=>a+'–'+b).join('、')+' 毫秒' : '无重合'}}</span>
        </div>
      </div>
      <div class="result">
        <strong>{{clip.ms}} 毫秒，共 {{clip.frames}} 个采样帧</strong>
        <div>{{clip.ms ? '高音已开始，第一段低音还要再响 200 毫秒。' : clip.high[0][0]===600
          ? '第 600 毫秒恰好交接。左边结束的时刻归右边，重合时长仍是零。'
          : '第一段低音结束，隔了 100 毫秒才听到高音。'}}</div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
audio { display:block; width:100%; margin:.8em 0 1em; min-width:0; }
.axes { display:flex; justify-content:space-between; font-size:.82em; position:relative; }
.axes span:nth-child(2),.axes span:nth-child(3) { position:absolute; transform:translateX(-50%); }
.axes span:nth-child(2) { left:33.3333%; }
.axes span:nth-child(3) { left:66.6667%; }
.track { margin:.35em 0 .7em; }
.rail { position:relative; height:.85em; border-radius:.15em; background:var(--tint); }
.rail::after { content:''; position:absolute; inset:0 33.3333%; border-inline:1px solid var(--vp-c-divider); }
.rail i { position:absolute; height:100%; background:var(--mark); }
.high .rail i { background:var(--alt); }
.both .rail i { background:repeating-linear-gradient(135deg,var(--mark) 0 4px,var(--alt) 4px 8px); }
.kv { margin-top:.18em; }
</style>
