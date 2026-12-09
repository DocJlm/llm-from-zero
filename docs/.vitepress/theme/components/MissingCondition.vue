<script setup>
import {computed,ref,useId} from 'vue'
import {concealCondition,tryAnswer} from '../utils/missing-condition.mjs'
import {fixture} from '../data/controlled-comparisons-examples.json'

const uid=useId()
const hidden=ref('11')
const bits=ref('11001111')
const rules=computed(()=>concealCondition(fixture,hidden.value))
const current=computed(()=>tryAnswer(rules.value,bits.value))
const groups=[['P1',1,2],['P2',3,4],['P3',5,6,7,8]]
const modes=[['question','题目等权'],['parent','材料等权']]
const presets=[['11001111','六题甲'],['11111100','六题乙'],['00000000','全失败'],['11111111','全成功']]
const pretty=x=>x.replace('-','−')
function toggle(i){
  const next=bits.value[i]==='1'?'0':'1'
  bits.value=bits.value.slice(0,i)+next+bits.value.slice(i+1)
}
function reset(){
  hidden.value='11'
  bits.value=presets[0][0]
}
</script>

<template>
  <section class="missing-condition" :aria-labelledby="uid" :data-answer="bits" :data-hidden="hidden">
    <header>
      <strong :id="uid">留下一格，试填八个答案</strong>
      <button type="button" class="reset" @click="reset">复位</button>
    </header>
    <label :for="uid+'-key'">遮住哪组结果</label>
    <select v-model="hidden" :id="uid+'-key'">
      <option value="00">00 · 两段资料，基础要求</option>
      <option value="10">10 · 四段资料，基础要求</option>
      <option value="01">01 · 两段资料，标明依据</option>
      <option value="11">11 · 四段资料，标明依据</option>
    </select>
    <p class="sign">I = 11 − 01 − 10 + 00 <span>各编号代表该组均值</span></p>
    <p>只改 {{hidden}} 组。点题号切换，1 表示成功，0 表示失败。换组时保留这八个假想答案。</p>
    <div class="ballot">
      <div class="group" v-for="[name,...qs] of groups" :key="name" :style="{'--size':qs.length}">
        <span>{{name}} · {{qs.length===2?'每题两票':'每题一票'}}</span>
        <button v-for="q of qs" type="button" :key="q" :aria-label="'Q'+q+' 成功'"
                :aria-pressed="bits[q-1]==='1'" @click="toggle(q-1)">
          <small>Q{{q}}</small><b>{{bits[q-1]}}</b>
        </button>
      </div>
    </div>
    <div class="presets">
      <button v-for="[code,name] of presets" type="button" :key="code" :aria-pressed="bits===code" @click="bits=code">{{name}}</button>
    </div>
    <div class="results" aria-live="polite" aria-atomic="true">
      <div class="summary"><span>{{hidden}} 组假想答案</span><b>{{bits}}</b></div>
      <div v-for="[mode,name] of modes" :key="mode" class="result" :data-mode="mode">
        <div class="line">
          <strong>{{name}}</strong>
          <span>{{current[mode].score}} / {{rules[mode].total}} {{mode==='question'?'题':'票'}}</span>
          <b>I = {{pretty(current[mode].interaction)}}</b>
        </div>
        <div class="plot" aria-hidden="true">
          <div v-for="point of rules[mode].points" :key="point.score"
               :class="{selected:current[mode].score===point.score,origin:point.numerator===0}"
               :title="'I = '+pretty(point.value)+'，共 '+point.count+' 种'">
            <i :style="{height:(point.count*100/rules[mode].maximumCount)+'%'}"></i>
          </div>
        </div>
        <div class="scale">
          <span>{{pretty(rules[mode].points[0].value)}}</span>
          <span>交互量 I</span>
          <span>{{pretty(rules[mode].points.at(-1).value)}}</span>
        </div>
        <p>得到当前值有 {{current[mode].count}} 种填法，得到零有 {{rules[mode].zeroCount}} 种。</p>
      </div>
    </div>
    <p class="key">每条柱代表一个可能的 I，越高表示填法越多。橙柱是当前答案，底部短线标出零。两图各按本图最高柱缩放。</p>
    <details>
      <summary>查看两种算法的全部填法计数</summary>
      <div v-for="[mode,name] of modes" :key="mode">
        <b>{{name}} · 共 256 种</b>
        <dl>
          <div v-for="point of rules[mode].points" :key="point.score" :class="{picked:current[mode].score===point.score}">
            <dt>I = {{pretty(point.value)}}</dt><dd>{{point.count}} 种</dd>
          </div>
        </dl>
      </div>
    </details>
  </section>
</template>

<style scoped>
.missing-condition{--ink:#175885;--mark:#9f481a;--pale:#d2e2ee;--paper:var(--vp-c-bg);margin:28px 0;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);padding:clamp(12px,3vw,24px);border-radius:5px;font-size:14px;font-variant-numeric:tabular-nums}
.dark .missing-condition{--ink:#9ed5fc;--mark:#ffb07d;--pale:#435b70}
header,.summary,.line,.scale,.sign,dl>div{display:flex;align-items:center;flex-wrap:wrap;justify-content:space-between;gap:6px}
header strong{font-size:18px}
label{display:block;margin:18px 0 6px;font-weight:600}
button,select,summary{font:inherit;min-height:44px;cursor:pointer}
button,select{border-radius:4px;border:1px solid var(--vp-c-divider);background:var(--paper);color:inherit;padding:4px 8px}
button:hover,select:hover{border-color:var(--ink)}
:is(select,button,summary):focus-visible{outline:3px solid var(--ink);outline-offset:2px}
.reset{color:var(--ink);padding-inline:12px}
select{width:100%;font-weight:600;padding:8px}
.missing-condition p{font-size:14px;line-height:1.75;margin:13px 0}
.sign{color:var(--ink);font:600 14px var(--vp-font-family-mono);padding-bottom:12px;border-bottom:1px solid var(--vp-c-divider)}
.sign span,.key,.group span,.scale,.result p{color:var(--vp-c-text-2);font:400 13px/1.7 var(--vp-font-family-base)}
.ballot{display:grid;grid-template-columns:1fr 1fr 2fr;gap:9px}
.group{display:grid;grid-template-columns:repeat(var(--size),minmax(0,1fr));gap:5px}
.group span{grid-column:1/-1;text-align:center;border-bottom:2px solid var(--pale);padding-bottom:4px}
.group button{display:grid;align-content:center;gap:3px;font-family:var(--vp-font-family-mono);line-height:1.3;min-height:56px;padding-inline:2px}
.group small{font-size:12px}
.group b{font-size:17px}
.group button[aria-pressed=true]{color:var(--paper);background:var(--ink);border-color:var(--ink)}
.presets{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:15px 0 21px}
.presets button{font-size:13px;padding-inline:2px}
.presets button[aria-pressed=true]{color:var(--ink);border-color:var(--ink);box-shadow:inset 0 -2px var(--ink);font-weight:600}
.summary{padding:10px 12px;background:var(--vp-c-bg-soft)}
.summary b,.line b,.scale{font-family:var(--vp-font-family-mono)}
.summary b{letter-spacing:.12em}
.result{padding:13px 0 5px;border-bottom:1px solid var(--vp-c-divider)}
.line b{font-size:19px;line-height:1.5;color:var(--mark)}
.line span{font-size:13px}
.plot{display:flex;gap:4px;height:68px;margin:12px 0 10px;border-bottom:1px solid var(--vp-c-divider)}
.plot div{position:relative;flex:1;display:flex;align-items:end}
.plot i{width:100%;display:block;background:var(--pale);min-height:2px;border-radius:2px 2px 0 0}
.plot .origin:after{content:'';position:absolute;bottom:-5px;left:0;width:100%;height:3px;background:var(--ink)}
.plot .selected i{background:var(--mark)}
.missing-condition .result p,.missing-condition .key{font-size:13px}
.missing-condition .result p{margin:8px 0}
summary{color:var(--ink);padding:10px 0}
dl{margin:8px 0 18px}
dl>div{padding:6px 10px;border-bottom:1px solid var(--vp-c-divider);font-family:var(--vp-font-family-mono)}
.picked{color:var(--mark);background:var(--vp-c-bg-soft);font-weight:600}
dd{margin:0}
@media(max-width:560px){
  .ballot{grid-template-columns:1fr 1fr}
  .group:last-child{grid-column:1/-1}
  header strong{font-size:16px}
}
@media(max-width:355px){
  .presets{grid-template-columns:1fr 1fr}
  .line b{font-size:16px}
}
</style>
