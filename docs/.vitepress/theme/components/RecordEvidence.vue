<script setup>
import {computed,ref,useId} from 'vue'
import data from '../data/record-evidence.json'
import original from '../data/research-records-examples.json'
import {releaseView,packetView,variants,timeRange} from '../utils/record-evidence.mjs'

const props=defineProps({mode:{type:String,required:true}})
const uid=useId()
const tick=ref(150)
const kind=ref('last_observation')
const choice=ref('unaltered')
const isTime=computed(()=>props.mode==='time')
const time=computed(()=>releaseView(data,original.resource_states[0].fixture,tick.value,kind.value))
const r=computed(()=>time.value.record)
const packet=computed(()=>packetView(data,choice.value))
const info={
  unaltered:['保留原包','八个文件和清单都保留原样。'],
  content_only:['只改文件末尾的一个字节','把 inspection.json 末尾的换行换成空格。字节总数相同，读回的 JSON 值也相同，但文件摘要变了。'],
  content_and_updated_hash:['改一个字节，也更新摘要','清单已按新文件重算。文件和清单彼此吻合，拿出先前保存的清单摘要才看得出变化。'],
  omitted_file_and_entry:['拿掉一份文件和对应条目','清单只列七份文件，七份都能对上。翻到交付约定，仍少一份资源汇总。'],
  substitute_name:['文件换名，清单也跟着换名','仍有八份文件。约定的名字少了一个，同时多了一个新名字。只查数量会放过这个变化。']
}
const questions=['文件内容符合当前清单吗？','清单摘要与先前保存的相同吗？','文件名与原定清单范围完全一致吗？']
const labels={prep:'准备',A:'A',B:'B 失败',C:'C',evaluation:'评估','C-next':'C-next'}
const full=computed(()=>JSON.stringify({
  evidence:isTime.value?time.value:packet.value,source_hashes:data.sources,
  audit:data.audit_sha256,archive:data.archive_sha256,runtime:data.runtime
},null,2))
function reset(){
  tick.value=150
  kind.value='last_observation'
  choice.value='unaltered'
}
</script>

<template>
  <section class="record-evidence" :data-evidence="mode" :aria-labelledby="uid">
    <header>
      <strong :id="uid">{{isTime?'C 的两台设备，算到哪一秒？':'收到八份文件，就齐了吗？'}}</strong>
      <button type="button" @click="reset">复位</button>
    </header>
    <template v-if="isTime">
      <p>先把时间拖到 170 秒，记下 GPU-A 的占用。保持 170 不变，再换一份结束记录。</p>
      <div class="readout">
        <label :for="uid+'-time'">C 的记录时刻</label>
        <output :for="uid+'-time'">{{tick}} 秒</output>
      </div>
      <input :id="uid+'-time'" v-model.number="tick" type="range" min="150" max="180" step="1" :aria-valuetext="tick+' 秒'">
      <div class="ticks">
        <button v-for="n in [150,160,170,180]" :key="n" type="button" :aria-pressed="tick===n" @click="tick=n">{{n}}</button>
      </div>
      <label :for="uid+'-kind'">这份记录说明了什么？</label>
      <select :id="uid+'-kind'" v-model="kind">
        <option value="last_observation">只确认当时仍在占用</option>
        <option value="release_confirmed">确认失败并已释放设备</option>
      </select>
      <div class="highlight" aria-live="polite">
        <span>GPU-A 已知占用</span>
        <strong>{{time.confirmed?'合计':'至少'}} {{r.gpu_a.known_device_seconds}} 设备秒</strong>
        <span class="equation">240 + 60 + {{2*(tick-120)}} + 120</span>
      </div>
      <div class="timeline" role="group" aria-label="六条分配和合并后的已知区间，单位为秒">
        <div class="axis"><span>尝试</span><span><i>−20</i><i>110</i><i>240</i></span><span>至（秒）</span></div>
        <div v-for="row in time.rows" :key="row.id" class="track" :data-attempt="row.attempt" :class="{changing:row.attempt==='C'}">
          <span>{{labels[row.attempt]}}</span>
          <div class="lane" aria-hidden="true"><i :style="row.bar" :class="{open:row.open}"></i></div>
          <span>{{row.stop}}{{row.open?'⁺':''}}</span>
        </div>
        <div class="track merged">
          <span>并集</span>
          <div class="lane" aria-hidden="true"><i v-for="(bar,i) of time.bands" :key="i" :style="bar"></i></div>
          <span>{{r.union_seconds}} 秒</span>
        </div>
      </div>
      <p class="legend" v-if="!time.confirmed">空心圆与 ⁺ 表示最后一次确认占用，右边还有多久未知。</p>
      <p class="legend" v-else>实心条画到确认释放时刻。C-next 是另一次分配。</p>
      <dl class="metrics" aria-live="polite">
        <div><dt>各段历时相加</dt><dd>{{r.sum_seconds}} 秒</dd></div>
        <div><dt>并集覆盖</dt><dd>{{r.union_seconds}} 秒</dd></div>
        <div><dt>首尾包络</dt><dd>{{r.envelope_seconds}} 秒</dd></div>
        <div><dt>包络内未覆盖</dt><dd>{{r.uncovered_seconds}} 秒</dd></div>
      </dl>
      <p class="explain">{{tick<=160?'评估一直覆盖到 160 秒。C 在这之前增加的设备秒，没有让并集变长。':'超过 160 秒后，C 多覆盖了原先的 '+(tick-160)+' 秒空档，设备秒还要乘以 2。'}}{{time.confirmed?'已观察的分配都有结束记录。':'C 的释放时间仍未知，未覆盖的部分不能当作空闲时间。'}}</p>
      <p class="note">作者设定的统一时间轴。只改 C，未开始的计划不计入。CPU-slot 仍是 80 槽位秒，GPU-B 仍是 60 设备秒。</p>
    </template>
    <template v-else>
      <p>检查程序实际读过五组文件。先只改文件，再连清单一起改，最后试试把资源汇总换个名字。</p>
      <label :for="uid+'-variant'">选择记录包</label>
      <select :id="uid+'-variant'" v-model="choice"><option v-for="key in variants" :key="key" :value="key">{{info[key][0]}}</option></select>
      <div aria-live="polite">
        <div class="highlight"><span>清单列出 {{packet.listed}} 份文件，另有清单本身</span>
          <strong :class="{bad:!packet.check.accepted}">{{packet.check.accepted?'三项均通过':'未满足交付要求'}}</strong>
        </div>
        <div class="checks">
          <div v-for="(title,i) of questions" :key="title">
            <span>{{title}}</span><strong :class="{bad:!packet.passes[i]}">{{packet.passes[i]?'是':'否'}}</strong>
          </div>
        </div>
        <p v-if="packet.check.missing.length" class="names">缺少 <code>{{packet.check.missing.join(', ')}}</code></p>
        <p v-if="packet.check.extra.length" class="names">多出 <code>{{packet.check.extra.join(', ')}}</code></p>
        <p class="explain">{{info[choice][1]}}</p>
      </div>
      <details class="hashes">
        <summary>核对先后两份清单的摘要</summary>
        当前包<code>{{packet.check.manifest_sha256}}</code>
        先前单独保存<code>{{packet.anchor}}</code>
      </details>
      <p class="note">页面回看已保存的检查结果。原值的可信来源、实验设计与结论仍须另查。</p>
    </template>
    <details class="evidence"><summary>查看本次选择的数值和来源摘要</summary><pre tabindex="0">{{full}}</pre></details>
  </section>
</template>

<style scoped>
.record-evidence{--pen:#195e8c;--change:#9b4619;--wash:#e1eef6;--line:var(--vp-c-divider);margin:24px 0;padding:clamp(13px,3vw,24px);background:var(--vp-c-bg);border:1px solid var(--line);border-block-start:3px solid var(--pen);border-radius:5px;font-size:14px;font-variant-numeric:tabular-nums}
.dark .record-evidence{--pen:#9dd5ff;--change:#ffb281;--wash:#263c4c}
header,.readout,.checks>div{display:flex;align-items:center;justify-content:space-between;gap:8px}
header strong{font-size:18px;line-height:1.5}
.record-evidence p{margin:14px 0;font-size:14px;line-height:1.8}
button,select,summary,input{cursor:pointer;font:inherit;min-height:44px}
button,select{border-radius:4px;background:var(--vp-c-bg);border:1px solid var(--line);padding:6px 10px}
button{color:var(--pen);white-space:nowrap;font-weight:600}
button:hover,select:hover{border-color:var(--pen)}
:is(button,select,input,summary,pre):focus-visible{outline:3px solid var(--pen);outline-offset:3px}
label{display:block;font-weight:600;font-size:14px}
select{width:100%;margin-top:6px;color:inherit;appearance:auto}
.readout{margin-top:20px}
output,.highlight strong,.metrics dd{font:600 20px/1.5 var(--vp-font-family-mono);color:var(--pen)}
input[type=range]{display:block;width:100%;accent-color:var(--change);appearance:auto}
.ticks{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-bottom:20px}
.ticks button[aria-pressed=true]{background:var(--pen);border-color:var(--pen);color:var(--vp-c-bg)}
.highlight{padding:14px 16px;margin-top:18px;background:var(--wash);display:grid;gap:4px}
.highlight span{font-size:13px}
.highlight .equation{font-family:var(--vp-font-family-mono)}
.timeline{margin:20px 0 10px;font:13px/1.6 var(--vp-font-family-mono)}
.axis,.track{display:grid;grid-template-columns:62px 1fr 54px;gap:7px;align-items:center;min-height:32px}
.axis{font-size:12px;color:var(--vp-c-text-2)}
.axis span:nth-child(2){display:flex;justify-content:space-between}
.axis i{font-style:normal}
.axis span:last-child,.track span:last-child{text-align:right}
.track{color:var(--pen)}
.track span:first-child{color:var(--vp-c-text-1)}
.lane{position:relative;height:11px;background:var(--vp-c-bg-soft)}
.lane i{display:block;position:absolute;top:0;height:100%;background:currentColor;border-radius:1px}
.changing,.changing span:first-child{color:var(--change);font-weight:600}
.open:after{position:absolute;content:'';width:11px;height:11px;right:0;transform:translateX(50%);border-radius:50%;box-sizing:border-box;background:var(--vp-c-bg);border:2px solid var(--change)}
.merged{border-top:1px solid var(--line);padding-top:10px;margin-top:5px;font-weight:600}
.merged .lane{background:repeating-linear-gradient(-45deg,transparent 0 3px,var(--line) 3px 5px)}
.record-evidence .legend,.record-evidence .note{font-size:13px;color:var(--vp-c-text-2)}
.metrics{margin:18px 0;display:grid;grid-template-columns:1fr 1fr;gap:12px}
.metrics>div{border-top:1px solid var(--line);padding-top:9px}
.metrics dt{font-size:13px}
.metrics dd{margin:3px 0}
.explain{border-inline-start:2px solid var(--change);padding-left:12px}
.checks>div{padding:13px 0;border-bottom:1px solid var(--line)}
.checks strong{color:var(--pen)}
.checks strong.bad,.highlight strong.bad{color:var(--change)}
.record-evidence code{white-space:normal;overflow-wrap:anywhere;color:inherit;font-size:12px}
.hashes code{display:block;margin:5px 0 10px}
details{border-top:1px solid var(--line);font-size:13px}
summary{padding:11px 0;color:var(--pen)}
pre{overflow:auto;max-width:100%;max-height:290px;padding:12px;background:var(--vp-c-bg-soft);font-size:12px}
@media(max-width:500px){
  header strong{font-size:16px}
  .axis,.track{grid-template-columns:48px 1fr 46px;gap:6px;font-size:12px}
  .ticks button{padding-inline:4px}
  .highlight strong,.metrics dd{font-size:18px}
}
</style>
