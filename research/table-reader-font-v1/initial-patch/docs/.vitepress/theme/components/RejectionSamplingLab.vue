<script setup>
import {computed,ref,useId} from 'vue'
import {PRESETS,parseDistribution,distribution,chainExample,decimal as n} from '../utils/rejection-sampling.mjs'
const props=defineProps({mode:{type:String,default:'distribution'}}),uid=useId()
const p=ref(PRESETS[0].p),q=ref(PRESETS[0].q),oldBonus=ref(false),wrongAverage=ref(false)
const result=computed(()=>distribution(p.value,q.value)),chain=computed(()=>chainExample(oldBonus.value))
function valid(text){try{parseDistribution(text);return true}catch{return false}}
const pValid=computed(()=>valid(p.value)),qValid=computed(()=>valid(q.value))
function preset(item){p.value=item.p;q.value=item.q}
function reset(){preset(PRESETS[0]);oldBonus.value=false;wrongAverage.value=false}
</script>

<template>
  <section class="rs-lab" :data-rs-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span>概率校正工作台</span><small>原创有限分布 · 不运行语言模型</small></header>
    <h3 :id="uid+'-title'">{{mode==='distribution'?'留下的，加上补回的':'多走一步，就要换一个前缀'}}</h3>
    <template v-if="mode==='distribution'">
      <p>三个符号A、B、C。先从草稿q提出候选，再由目标p验证；下表把所有候选的概率质量合在一起，不是某一次随机抽样。</p>
      <div class="rs-presets"><button v-for="item in PRESETS" :key="item.id" type="button" :data-preset="item.id" @click="preset(item)">{{item.label}}</button></div>
      <div class="rs-inputs"><div><label :for="uid+'-p'">目标分布 p</label><input :id="uid+'-p'" v-model="p" type="text" :aria-invalid="!pValid" :aria-describedby="uid+'-help'"></div><div><label :for="uid+'-q'">草稿分布 q</label><input :id="uid+'-q'" v-model="q" type="text" :aria-invalid="!qValid" :aria-describedby="uid+'-help'"></div></div>
      <p :id="uid+'-help'" class="rs-note">按A、B、C顺序输入三个小数，逗号分隔，总和为1。可包含0；网页不会替你改变分布。</p>
      <p v-if="!result.valid" role="alert" class="rs-alert">{{result.error}}</p>
      <template v-else>
        <div class="rs-metrics" aria-live="polite"><div><span>随机提议 RS 接受率</span><strong data-value="rs">{{n(result.accepted)}}</strong></div><div><span>确定提议 TO 接受率</span><strong data-value="to">{{n(result.to)}}</strong></div><div><span>拒绝质量 = TV</span><strong data-value="tv">{{n(result.tv)}}</strong></div></div>
        <div class="rs-scroll" tabindex="0" role="region" aria-label="三符号概率质量表，可横向滚动"><table><caption>绿色条为接受质量，橙色条为拒绝后补回的质量；两部分相加恢复p。</caption><thead><tr><th scope="col">符号</th><th scope="col">目标p</th><th scope="col">提议q</th><th scope="col">接受质量</th><th scope="col">补回质量</th><th scope="col">最终概率</th></tr></thead><tbody><tr v-for="(symbol,i) in ['A','B','C']" :key="symbol" :data-symbol="symbol"><th scope="row">{{symbol}}</th><td data-col="p">{{n(result.p[i])}}</td><td data-col="q">{{n(result.q[i])}}</td><td data-col="joint">{{n(result.joint[i])}}</td><td data-col="residualMass">{{n(result.residualMass[i])}}</td><td><strong data-col="output">{{n(result.output[i])}}</strong><div class="rs-bar" aria-hidden="true"><i :style="{width:result.joint[i]*100+'%'}"/><i class="rs-correction" :style="{width:result.residualMass[i]*100+'%'}"/></div></td></tr></tbody></table></div>
        <p class="rs-condition" data-value="residual">{{result.residual?'已经发生拒绝时，按这个条件分布补回：['+result.residual.map(n).join(', ')+']。':'p与q相同，没有拒绝分支；不对全零残差做归一化。'}}</p>
        <p class="rs-note">TO固定提出{{['A','B','C'][result.chosen]}}（并列时取靠前符号），接受概率仍由p决定。目标熵为<span data-value="entropy">{{n(result.entropy)}}</span> nats；熵不是RS接受率的唯一决定因素。数值四舍五入到六位。</p>
      </template>
    </template>
    <template v-else>
      <p>这里完整枚举Lab132的二符号、两步草稿树。第一步通过后，前缀0占5/6、前缀1占1/6；它们第二步的接受率分别为1和0.2。</p>
      <div class="rs-checks"><label><input v-model="wrongAverage" type="checkbox">故意使用未筛选前缀的平均接受率</label><label><input v-model="oldBonus" type="checkbox">故意把额外token移回前一位置</label></div>
      <div class="rs-metrics" aria-live="polite"><div><span>第二步使用的接受率</span><strong data-value="second">{{n(wrongAverage?chain.secondMarginal:chain.secondConditional)}}</strong></div><div><span>{{wrongAverage?'错误推算的草稿数':'正确期望草稿数'}}</span><strong data-value="mean">{{n(wrongAverage?chain.wrongMean:chain.mean)}}</strong></div><div><span>正确每轮输出数（含额外1个）</span><strong data-value="block">{{n(chain.blockOutput)}}</strong></div></div>
      <p class="rs-condition" data-value="average-condition">{{wrongAverage?'0.6 × 0.6忽略了前缀被筛选的事实，得到0.96；下面的完整概率树仍按真实条件计算。':'两步一起通过为0.5×1+0.1×0.2=0.52，所以期望草稿数为0.6+0.52=1.12。'}}</p>
      <div class="rs-scroll" tabindex="0" role="region" aria-label="三符号序列联合概率表，可横向滚动"><table><caption>每轮输出不足三个符号时，用目标分布补齐，再比较相同长度的八种序列。</caption><thead><tr><th scope="col">输出序列</th><th scope="col">直接按目标生成</th><th scope="col">草稿验证后生成</th><th scope="col">绝对差</th></tr></thead><tbody><tr v-for="(value,i) in chain.output" :key="i" :data-sequence="i.toString(2).padStart(3,'0')"><th scope="row">{{i.toString(2).padStart(3,'0')}}</th><td data-col="expected">{{n(chain.expected[i])}}</td><td data-col="actual">{{n(value)}}</td><td data-col="error">{{n(Math.abs(value-chain.expected[i]))}}</td></tr></tbody></table></div>
      <p :class="oldBonus?'rs-alert':'rs-condition'" data-value="bonus-condition">{{oldBonus?'位置错移后，概率仍然加到1，却不再是目标分布。':'额外token使用所有已接受前缀，八种序列均恢复目标概率。'}} 最大差为 <strong data-value="max-error">{{n(chain.maxError)}}</strong>。</p>
      <p class="rs-note">两个勾选是独立的诊断：错误均值只改变上方估计；位置错误改变完整输出分布。两步草稿的接受数量分布仍为[0.4, 0.08, 0.52]。</p>
    </template>
    <button class="rs-reset" type="button" @click="reset">恢复初始例子</button>
  </section>
</template>

<style scoped>
.rs-lab{margin:2rem 0;padding:1.25rem;border:1px solid var(--vp-c-divider);border-radius:16px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0}.rs-lab header{display:flex;justify-content:space-between;gap:.7rem;flex-wrap:wrap;color:var(--vp-c-text-2);font-size:.8rem}.rs-lab header span{font-weight:700;letter-spacing:.08em}.rs-lab h3{margin:.8rem 0!important;font-size:1.35rem}.rs-lab p{line-height:1.75}.rs-inputs{display:grid;grid-template-columns:1fr 1fr;gap:.8rem}.rs-inputs label{display:block;font-weight:650;margin-bottom:.35rem}.rs-lab input[type=text]{width:100%;box-sizing:border-box;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:7px;padding:.65rem;color:var(--vp-c-text-1);font:inherit;font-size:.9rem}.rs-lab input[aria-invalid=true]{border-color:var(--vp-c-danger-1)}.rs-presets{display:flex;gap:.4rem;flex-wrap:wrap;margin:1rem 0}.rs-lab button{border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);border-radius:7px;padding:.45rem .65rem;font:inherit;font-size:.85rem;cursor:pointer;color:var(--vp-c-text-1)}.rs-lab button:hover{border-color:var(--vp-c-brand-1)}.rs-lab :is(input,button,.rs-scroll):focus-visible{outline:3px solid var(--vp-c-brand-1);outline-offset:3px}.rs-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.5rem;margin:1rem 0}.rs-metrics>div{padding:.75rem;background:var(--vp-c-bg);border-radius:8px}.rs-metrics span{display:block;font-size:.8rem;color:var(--vp-c-text-2);line-height:1.5}.rs-metrics strong{display:block;font-size:calc(var(--ev-table-unit) * 20);font-variant-numeric:tabular-nums;margin-top:.35rem}.rs-scroll{overflow:auto;max-width:100%;border:1px solid var(--vp-c-divider);border-radius:8px}.rs-scroll table{display:table;margin:0;width:100%;min-width:520px;font-size:calc(var(--ev-table-unit) * 12.8);border-collapse:collapse}.rs-scroll th,.rs-scroll td{padding:.55rem .45rem;min-width:0;white-space:nowrap;text-align:right;font-variant-numeric:tabular-nums}.rs-scroll th:first-child{text-align:left}.rs-scroll caption{text-align:left;padding:.65rem;line-height:1.6;color:var(--vp-c-text-2);white-space:normal}.rs-bar{display:flex;height:5px;width:100%;background:var(--vp-c-divider);margin-top:.4rem}.rs-bar i{background:#22866d;height:100%}.rs-bar i.rs-correction{background:#b6742c}.rs-note{font-size:.8rem;color:var(--vp-c-text-2)}.rs-condition,.rs-alert{padding:.75rem;border-left:3px solid var(--vp-c-brand-1);background:var(--vp-c-bg);overflow-wrap:anywhere}.rs-alert{border-left-color:var(--vp-c-danger-1)}.rs-checks{display:grid;gap:.65rem;padding:.8rem 0}.rs-checks label{display:flex;align-items:flex-start;gap:.5rem;font-size:.9rem}.rs-checks input{margin-top:.35rem;flex:none}.rs-reset{margin-top:.5rem}@media(max-width:600px){.rs-lab{padding:.8rem}.rs-inputs,.rs-metrics{grid-template-columns:1fr}.rs-metrics>div{display:flex;align-items:center;justify-content:space-between;gap:.6rem}.rs-metrics strong{margin:0;font-size:calc(var(--ev-table-unit) * 17.6)}.rs-metrics span{max-width:64%}}
</style>
