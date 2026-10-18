<script setup>
import {ref,watch,onBeforeUnmount} from 'vue'
import {query} from './client'
const props=defineProps({api:Function,bundle:String,view:Object,scope:Number,highlight:Object})
const emit=defineEmits(['select'])
const url=ref(''),error=ref(''),box=ref(null),start=ref('0'),end=ref('1'),svg=ref(null),audio=ref(null)
const segmentEnabled=ref(false),selectMode=ref(false),coordinates=ref([0,0,1,1])
const originalSize=ref(false)
let version=0,anchor=null
function clear(){if(url.value)URL.revokeObjectURL(url.value);url.value='';box.value=null;anchor=null;segmentEnabled.value=false;selectMode.value=false;originalSize.value=false}
watch([()=>props.bundle,()=>props.view?.view_id,()=>props.scope],async()=>{
  const ticket=++version;clear();error.value=''
  if(!props.view||props.view.visibility==='redacted')return
  if(props.view.kind==='image')coordinates.value=[0,0,props.view.metadata.width,props.view.metadata.height]
  try{const blob=await props.api(query('/api/media',{bundle_id:props.bundle,view_id:props.view.view_id}),undefined,true);if(ticket!==version)return;url.value=URL.createObjectURL(blob);end.value=String(props.view.kind==='audio'?Math.min(1,props.view.metadata.frames/props.view.metadata.rate_hz):1)}catch(e){if(ticket===version)error.value=e.message}
},{immediate:true})
onBeforeUnmount(()=>{version++;clear()})
function point(event){const rect=svg.value.getBoundingClientRect(),m=props.view.metadata;return [Math.max(0,Math.min(m.width,Math.round((event.clientX-rect.left)*m.width/rect.width))),Math.max(0,Math.min(m.height,Math.round((event.clientY-rect.top)*m.height/rect.height)))]}
function down(e){if(e.button!==0||(e.pointerType==='touch'&&!selectMode.value))return;anchor=point(e);svg.value.setPointerCapture(e.pointerId);box.value=null}
function move(e){if(!anchor)return;const p=point(e);box.value=[Math.min(anchor[0],p[0]),Math.min(anchor[1],p[1]),Math.max(anchor[0],p[0]),Math.max(anchor[1],p[1])]}
function up(e){if(!anchor)return;move(e);anchor=null;selectMode.value=false;if(box.value&&box.value[2]>box.value[0]&&box.value[3]>box.value[1]){coordinates.value=[...box.value];emit('select',{kind:'image',units:'pixel',box:[...box.value]})}box.value=null}
function coordinateSelection(){const b=coordinates.value,m=props.view.metadata;if(!b.every(Number.isInteger)||b[0]<0||b[1]<0||b[2]<=b[0]||b[3]<=b[1]||b[2]>m.width||b[3]>m.height){error.value='请填写位于图内的整数边界。';return}box.value=null;error.value='';emit('select',{kind:'image',units:'pixel',box:[...b]})}
function interval(){const a=Number(start.value),b=Number(end.value),duration=props.view.metadata.frames/props.view.metadata.rate_hz;if(!Number.isFinite(a)||!Number.isFinite(b)||a<0||b<=a||b>duration){error.value='请选择位于这段声音中的有效起止时间。';return}error.value='';segmentEnabled.value=true;emit('select',{kind:'audio',units:'second',interval:[String(a),String(b)]});if(audio.value)audio.value.currentTime=a}
function stopAtEnd(){if(segmentEnabled.value&&audio.value&&audio.value.currentTime>=Number(end.value))audio.value.pause()}
function fullPlayback(){segmentEnabled.value=false;if(audio.value){audio.value.currentTime=0;audio.value.play().catch(()=>{})}}
const shownBox=()=>box.value||(props.highlight?.kind==='image'?(props.highlight.units==='pixel'?props.highlight.box:props.highlight.box.map((v,i)=>v*(i%2?props.view.metadata.height:props.view.metadata.width)/1000)):null)
</script>
<template>
  <section class="media-reader" aria-label="材料原件">
    <p v-if="error" class="error" role="alert">{{error}}</p>
    <p v-if="view?.visibility==='redacted'" class="empty">此资料已隐藏，原件不再提供。</p>
    <div v-else-if="url&&view.kind==='image'" class="image-stage" :class="{original:originalSize}">
      <svg ref="svg" :class="{drawing:selectMode}" :viewBox="`0 0 ${view.metadata.width} ${view.metadata.height}`" :width="view.metadata.width" :height="view.metadata.height" role="img" :aria-label="'原图 '+view.view_id" @pointerdown="down" @pointermove="move" @pointerup="up" @pointercancel="anchor=null">
        <image :href="url" :width="view.metadata.width" :height="view.metadata.height"/>
        <rect v-if="shownBox()" class="selection-box" :x="shownBox()[0]" :y="shownBox()[1]" :width="shownBox()[2]-shownBox()[0]" :height="shownBox()[3]-shownBox()[1]"/>
      </svg>
    </div>
    <div v-else-if="url&&view.kind==='audio'" class="audio-stage">
      <p class="eyebrow">声音原件</p><h3>{{(view.metadata.frames/view.metadata.rate_hz).toFixed(3)}} 秒</h3>
      <audio ref="audio" :src="url" controls preload="metadata" @timeupdate="stopAtEnd"></audio>
      <div class="time-fields"><label>起点（秒）<input v-model="start" type="number" min="0" step="0.01"></label><label>终点（秒）<input v-model="end" type="number" min="0" step="0.01"></label></div>
      <button class="secondary" @click="interval">选择这个时间段</button><button class="text-button" @click="fullPlayback">播放完整录音</button><p class="muted">播放用于回听；保存的定位按实际采样点核对。</p>
    </div>
    <p v-else-if="view?.visibility!=='redacted'" class="empty">{{view?'正在读取原件…':'先选择一份材料。'}}</p>
    <p v-if="url&&view.kind==='image'" class="muted media-hint">在图上拖动框选依据，或使用右侧的整张视图。</p>
    <template v-if="url&&view.kind==='image'"><button class="secondary compact" :aria-pressed="originalSize" @click="originalSize=!originalSize">{{originalSize?'适应栏宽':'查看原始尺寸'}}</button><button class="secondary compact" :aria-pressed="selectMode" @click="selectMode=!selectMode">{{selectMode?'退出框选模式':'触屏框选'}}</button><details><summary>用坐标选择（键盘可操作）</summary><div class="coordinates"><label v-for="(label,i) in ['左','上','右','下']" :key="label">{{label}}<input v-model.number="coordinates[i]" type="number" min="0" step="1"></label></div><button class="secondary" @click="coordinateSelection">采用坐标范围</button></details></template>
  </section>
</template>
