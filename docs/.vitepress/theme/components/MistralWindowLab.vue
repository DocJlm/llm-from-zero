<script setup>
import {computed,ref,useId} from 'vue'
import {windowState} from '../utils/mistral-early.mjs'
const uid=useId(),q=ref(15),window=ref(4),layers=ref(2),evidence=ref(9),wrong=ref(false)
const result=computed(()=>windowState(q.value,window.value,layers.value,evidence.value))
const labels={direct:'直接可见',indirect:'经层传递',outside:'超过范围',future:'未来位置'}
function reset(){q.value=15;window.value=4;layers.value=2;evidence.value=9;wrong.value=false}
</script>
<template>
 <section class="mistral-lab" data-mistral-window :aria-labelledby="uid+'-title'">
  <header>01 / 阅读窗口与便签槽位<span>原创依赖范围示意；没有模型预测</span></header>
  <h3 :id="uid+'-title'">位置9的标签，还能传到位置15吗</h3>
  <div class="mi-controls">
   <label :for="uid+'-q'">正在处理的位置：<output>{{q}}</output><input :id="uid+'-q'" v-model.number="q" data-window-q type="range" min="0" max="15" /></label>
   <label :for="uid+'-w'">单层窗口 W：<output>{{window}}</output><input :id="uid+'-w'" v-model.number="window" data-window-w type="range" min="1" max="8" /></label>
   <label :for="uid+'-l'">连续局部层 L：<output>{{layers}}</output><input :id="uid+'-l'" v-model.number="layers" data-window-l type="range" min="1" max="4" /></label>
   <label :for="uid+'-e'">答案依据的位置：<output>{{evidence}}</output><input :id="uid+'-e'" v-model.number="evidence" data-window-e type="range" min="0" max="15" /></label>
  </div>
  <p class="mi-note">绿色是当前层直接可见的位置，棕色是多层传递可达的位置。点击任一便签可以移动依据；未来位置始终不能偷看。</p>
  <div class="mi-timeline" aria-label="16个输入位置">
   <button v-for="item in result.positions" :key="item.position" type="button" :data-position="item.position" :class="['mi-'+item.state,{'mi-selected':item.position===evidence}]" :aria-pressed="item.position===evidence" :aria-label="`位置${item.position}，${labels[item.state]}，选作依据`" @click="evidence=item.position"><b>{{item.position}}</b><small>{{labels[item.state]}}</small></button>
  </div>
  <div class="mi-result" role="status" aria-live="polite"><b data-window-status>依据{{evidence}}：{{labels[result.evidenceState]}}</b><p>单层直接读取 {{result.direct.join('、')}}；{{layers}}层最多依赖 {{result.reachable[0]}}…{{q}}。理论跨度为1＋{{layers}}×({{window}}−1)＝{{result.theoreticalSpan}}个位置，遇到序列开头就截短。</p></div>
  <p>“经层传递”只说明结构允许传来信息，不保证模型保留了这张标签的颜色。增加层数也没有增加每层直接保存的KV数量。</p>
  <div class="mi-scroll" role="region" tabindex="0" aria-label="循环缓存槽位表，窄屏可横向滚动"><table><caption>处理完位置{{q}}后的单层缓存：有效{{result.direct.length}}格 / 分配{{window}}格</caption><thead><tr><th scope="col">物理槽位</th><th scope="col">保存的绝对位置</th><th scope="col">有效状态</th></tr></thead><tbody><tr v-for="s in result.slots" :key="s.slot"><th scope="row">槽{{s.slot}}</th><td data-cache-position>{{s.position===null?'—':s.position}}</td><td>{{s.position===null?'尚未写入':'有效KV位置'}}</td></tr></tbody></table></div>
  <label class="mi-check"><input v-model="wrong" data-window-wrong type="checkbox" />比较历史单文件中多一格的下界</label>
  <p v-if="wrong" class="mi-warning" data-window-error>若下界写成q−W并包含端点，会得到 {{result.historicalWrong.join('、')}}（{{result.historicalWrong.length}}格）。这里正确窗口仍为{{result.direct.length}}格；靠近序列开头时差异可能暂时看不出来。</p>
  <p class="mi-note">槽位按绝对位置 mod W循环复用；RoPE仍使用绝对位置。这里画的是位置身份，没有模拟KV数值或注意力权重。</p>
  <button type="button" data-window-reset @click="reset">恢复位置15、窗口4、两层</button>
 </section>
</template>
<style scoped src="./mistral-early-lab.css"></style>
