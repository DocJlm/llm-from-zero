<script setup>
import {computed,ref,useId} from 'vue'
import {AV_ORDERS,referenceSequence} from '../utils/av-layout.mjs'
const uid=useId(),order=ref(AV_ORDERS[0]),soundtrack=ref(true),large=ref(false),audio=ref(5)
const names={image:'外观图',video:'运动视频',audio:'独立声音'}
const result=computed(()=>referenceSequence({order:order.value,soundtrack:soundtrack.value,large:large.value,audio:audio.value}))
const soundLabel=computed(()=>result.value.labels.find(x=>x.asset_id==='sound').label)
const reset=()=>{order.value=AV_ORDERS[0];soundtrack.value=true;large.value=false;audio.value=5}
</script>
<template>
  <section class="branch-lab av-reference" data-av-reference :aria-labelledby="uid+'-title'">
    <header><span>跟着材料走一遍</span><small>形状很小 · 编号规则相同</small></header>
    <h3 :id="uid+'-title'">同一段声音，为什么换了编号？</h3>
    <div class="branch-controls">
      <label :for="uid+'-order'">参考材料的顺序<select :id="uid+'-order'" v-model="order" data-control="order"><option v-for="o in AV_ORDERS" :key="o" :value="o">{{o.split(',').map(k=>names[k]).join(' → ')}}</option></select></label>
      <label :for="uid+'-audio'">目标每声道的行数<select :id="uid+'-audio'" v-model.number="audio" data-control="audio"><option :value="3">3行</option><option :value="5">5行</option></select></label>
      <label class="branch-check" :for="uid+'-soundtrack'"><input :id="uid+'-soundtrack'" v-model="soundtrack" data-control="soundtrack" type="checkbox">运动视频包含自己的声轨</label>
      <label class="branch-check" :for="uid+'-large'"><input :id="uid+'-large'" v-model="large" data-control="large" type="checkbox">目标视频从2×4×4潜在格改为7×4×6</label>
    </div>
    <p class="branch-condition" aria-live="polite">独立声音现在是 <strong data-value="sound-label">{{soundLabel}}</strong>。{{soundtrack?'运动视频的声轨也会占用Audio编号。':'去掉视频声轨后，只有独立声音占用Audio编号。'}}</p>
    <ol class="av-strips" aria-label="完整序列的连续行段">
      <li v-for="b in result.blocks" :key="b.name" :class="[b.modality,{target:!b.condition}]">
        <span class="av-row">{{b.first}}–{{b.last}}</span><strong>{{b.name}}</strong><span>{{b.rows}}行 · 起点{{b.time}}</span>
      </li>
    </ol>
    <div class="branch-metrics" aria-live="polite"><div><span>总行数</span><strong data-value="rows">{{result.rows}}</strong></div><div><span>视觉 / 音频参考行</span><strong data-value="references">{{result.videoReferenceRows}} / {{result.audioReferenceRows}}</strong></div><div><span>目标位置原点</span><strong data-value="origin">{{result.targetOrigin}}</strong></div></div>
    <p class="branch-note">左边是序列行号，从0开始；右边的“起点”是位置编码坐标，不是播放秒数。左右声道连续分段，时间起点相同。换顺序不会改变本例总长度，却会改变参考起点与编号。实线为条件，虚线为待生成目标。</p>
    <button type="button" @click="reset">恢复参考顺序</button>
  </section>
</template>
<style scoped>
.av-strips{list-style:none!important;padding:0!important;margin:1rem 0!important;display:grid;gap:.35rem}.av-strips li{display:grid;grid-template-columns:3.8rem minmax(0,1fr) auto;align-items:center;gap:.6rem;margin:0!important;padding:.55rem .65rem;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-left:4px solid var(--vp-c-brand-1);border-radius:4px;font-size:.8rem}.av-strips li.audio{border-left-color:#aa6a24}.av-strips li.text{border-left-color:var(--vp-c-text-2)}.av-strips li.target{border-style:dashed}.av-strips strong{font-size:.82rem;overflow-wrap:anywhere}.av-strips span{font-variant-numeric:tabular-nums}.av-row{color:var(--vp-c-text-2)}@media(max-width:420px){.av-strips li{grid-template-columns:3rem minmax(0,1fr);gap:.2rem .4rem}.av-strips li>span:last-child{grid-column:2;font-size:.75rem}.av-strips strong{font-size:.8rem}}
</style>
