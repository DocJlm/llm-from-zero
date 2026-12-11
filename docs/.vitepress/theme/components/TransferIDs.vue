<script setup>
import { computed, ref } from 'vue'
import results from '../data/answer-units.json'

const sources={teacher:'R1 教师',student:'五月学生',base:'Qwen 基座'}
const labels=['把书放回架上。','字母与算式','分开的 A 与重音','已合成的 Á','句首标记']
const example=ref(0)
const sender=ref('teacher')
const receiver=ref('student')
const item=computed(()=>results.tokens.rows[example.value])
const source=computed(()=>item.value.versions[sender.value])
const target=computed(()=>item.value.versions[receiver.value])
const text=computed(()=>source.value.decode[sender.value].text)
const reencoded=computed(()=>results.tokens.rows.find(r=>r.input===text.value).versions[receiver.value])
const copied=computed(()=>source.value.decode[receiver.value])
const quote=value=>JSON.stringify(value)
function swap(){
  const old=sender.value
  sender.value=receiver.value
  receiver.value=old
}
</script>

<template>
  <section class="study" aria-label="交换分词编号与文字">
    <div class="tools">
      <label>原文
        <select v-model.number="example">
          <option v-for="(name,i) in labels" :key="name" :value="i">{{name}}</option>
        </select>
      </label>
    </div>
    <div class="tools endpoints">
      <label>发送方
        <select v-model="sender"><option v-for="(name,id) in sources" :key="id" :value="id">{{name}}</option></select>
      </label>
      <label>接收方
        <select v-model="receiver"><option v-for="(name,id) in sources" :key="id" :value="id">{{name}}</option></select>
      </label>
      <button type="button" @click="swap">对调</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <div class="source">
        <div class="kv"><strong>发送方的编号</strong><span>{{source.ids.length}} 项</span></div>
        <div class="tokens"><b v-for="(id,i) in source.ids" :key="i">{{id}}</b></div>
      </div>
      <div class="result">
        <strong>照抄编号，让接收方读</strong>
        <div v-if="copied.missing.length" class="missing">接收方没有编号 {{copied.missing.join('、')}}，停止解码。</div>
        <div v-else class="raw">{{quote(copied.text)}}</div>
      </div>
      <div class="second">
        <div class="kv"><strong>改传文字 {{quote(text)}}</strong><span>{{reencoded.ids.length}} 项</span></div>
        <div class="quiet">接收方自己分词</div>
        <div class="tokens"><b v-for="(id,i) in reencoded.ids" :key="i">{{id}}</b></div>
        <div class="again">再读回 {{quote(reencoded.decode[receiver].text)}}</div>
      </div>
      <div v-if="item.input!==text" class="note">发送方读回的文字已做规范化，码点序列发生了变化。</div>
      <div v-if="target.decode[receiver].text!==item.input" class="note">接收方直接处理原文时，会把 A 和重音合成一个码点。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.endpoints,.source,.second {margin-top:.8em;}
.tokens {display:flex;flex-wrap:wrap;gap:.3em;margin:.35em 0;}
.tokens b {font-family:var(--vp-font-family-mono);font-size:.88em;background:var(--tint);padding:.12em .4em;border-radius:.22em;}
.second .tokens b {background:var(--vp-c-brand-soft);color:var(--mark);}
.raw,.again,.second strong,.missing,.note {overflow-wrap:anywhere;}
.raw,.again {white-space:pre-wrap;font-family:var(--vp-font-family-mono);font-size:.93em;}
.missing,.note {color:var(--alt);}
.note {margin-top:.5em;}
</style>
