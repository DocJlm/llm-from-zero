<script setup>
import {computed,ref,useId} from 'vue'
import {fimLayout} from '../utils/seed-code-lab.mjs'
const uid=useId(),choice=ref('english'),start=ref(9),end=ref(11),copyState=ref('')
const texts={english:'return price * count\n',mixed:'温度 = temperature + 1\n'}
const text=computed(()=>texts[choice.value]),length=computed(()=>Array.from(text.value).length),result=computed(()=>fimLayout(text.value,start.value,end.value))
function choose(){start.value=choice.value==='english'?9:9;end.value=11;copyState.value=''}
function moveStart(){if(start.value>end.value)end.value=start.value;copyState.value=''}
function moveEnd(){if(end.value<start.value)start.value=end.value;copyState.value=''}
async function copy(){try{await navigator.clipboard.writeText(result.value.prompt);copyState.value='已复制补空提示'}catch{copyState.value='复制未完成，可选中下方提示手动复制'}}
</script>
<template>
 <section class="seed-code-lab" data-seed-code-fim :aria-labelledby="uid+'-title'">
  <header>02 / 字符补空 <span>先切字符，再讨论分词</span></header>
  <h3 :id="uid+'-title'">把切口移进一个变量名</h3>
  <label :for="uid+'-text'">原始文本<select :id="uid+'-text'" v-model="choice" @change="choose"><option value="english">return price * count</option><option value="mixed">温度 = temperature + 1</option></select></label>
  <div class="code-controls">
   <label :for="uid+'-start'" class="code-range">中间段起点：{{start}}<input :id="uid+'-start'" v-model.number="start" type="range" min="0" :max="length" step="1" @input="moveStart" /></label>
   <label :for="uid+'-end'" class="code-range">中间段终点：{{end}}<input :id="uid+'-end'" v-model.number="end" type="range" min="0" :max="length" step="1" @input="moveEnd" /></label>
  </div>
  <div class="code-pieces" aria-live="polite"><p>前缀<code data-fim-prefix>{{result.prefix||'（空）'}}</code></p><p class="code-middle">待补中间<code data-fim-middle>{{result.middle||'（空）'}}</code></p><p>后缀<code data-fim-suffix>{{result.suffix||'（空）'}}</code></p></div>
  <p class="code-caption">SPM输入提示：后缀 → 前缀 → 中间开始标记</p>
  <pre class="code-output" tabindex="0" aria-label="SPM补空提示" data-fim-prompt>{{result.prompt}}</pre>
  <button type="button" @click="copy">复制补空提示</button><span class="code-copy-state" role="status">{{copyState}}</span>
  <p class="code-note">位置从0起，终点不含在中间段内。前缀＋中间＋后缀能还原原文；下面的提示重排了它们，尚未包含待生成答案。这里按字符码点切分，没有运行BPE分词器或模型。</p>
 </section>
</template>
<style scoped src="./seed-code-lab.css"></style>
