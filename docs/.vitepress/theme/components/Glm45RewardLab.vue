<script setup>
import {computed,ref,useId} from 'vue'
import {CASES,LABELS,rewardAccount,decimal as n,direction} from '../utils/glm45-reward.mjs'
const props=defineProps({mode:{type:String,default:'center'}}),uid=useId()
const selected=ref('length_conflict'),theta=ref('0'),includeEnvironment=ref(false)
const hasEnvironment=computed(()=>selected.value==='environment_padding')
const account=computed(()=>rewardAccount(selected.value,theta.value,includeEnvironment.value))
function changed(){if(!hasEnvironment.value)includeEnvironment.value=false}
function reset(){selected.value='length_conflict';theta.value='0';includeEnvironment.value=false}
</script>

<template>
  <section class="glm45-reward-lab" :data-reward-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="gr-kicker">{{mode==='center'?'01 / 分数接上概率':'02 / 同样的轨迹，不同的平均'}}</span><span>原创二元决定 · 不生成文本</span></header>
    <h3 :id="uid+'-title'">{{mode==='center'?'值等于零，梯度也等于零吗？':'先决定每份回答占多大权重'}}</h3>
    <p>主例中，短轨迹每步的特征是2，长轨迹每步是1，动作均为1。theta控制动作1的概率：sigmoid(theta × 特征)。改变起点或奖励，观察两种平均下的导数。</p>
    <div class="gr-controls">
      <div class="gr-wide"><label :for="uid+'-case'">教学案例</label><select :id="uid+'-case'" v-model="selected" @change="changed"><option v-for="c in CASES" :key="c.id" :value="c.id">{{LABELS[c.id]}}</option></select></div>
      <div><label :for="uid+'-theta'">参数theta起点</label><input :id="uid+'-theta'" v-model="theta" type="text" inputmode="decimal" :aria-invalid="!account.valid" :aria-describedby="uid+'-help'"></div>
      <div class="gr-presets"><span>换一个起点</span><div><button type="button" @click="theta='0'">0</button><button type="button" @click="theta='0.4'">0.4</button><button type="button" @click="theta='-1'">−1</button></div></div>
    </div>
    <p :id="uid+'-help'" class="gr-note">可填−8至8。theta为0时两个动作各占一半概率。下方数值保留六位小数。</p>
    <label class="gr-mask" :class="{'gr-disabled':!hasEnvironment}"><input v-model="includeEnvironment" type="checkbox" :disabled="!hasEnvironment">故意把环境占位步计入目标（错误对照）</label>
    <p class="gr-note">先选“插入三个环境占位步”再切换。环境返回可以成为后续上下文，但不应被当作模型自己选择的动作；本例只演示目标位置的排除。</p>
    <p v-if="!account.valid" role="alert" class="gr-error">{{account.error}}</p>
    <template v-else>
      <div class="gr-centered" aria-live="polite"><div><span>组内奖励均值</span><strong data-value="reward-mean">{{n(account.rewardMean)}}</strong></div><div><span>减均值后再平均</span><strong data-value="centered-mean">{{n(account.centeredMean)}}</strong></div><p>右侧这个数没有theta依赖。下面连接log概率的目标则可以有梯度。</p></div>
      <div class="gr-scroll" role="region" tabindex="0" :aria-label="mode==='center'?'奖励与优势对照，可横向滚动':'两份轨迹的梯度贡献，可横向滚动'">
        <table><caption>{{mode==='center'?'奖励来自构造样本，优势等于奖励减组内均值。':'每行已包含对应归约的分母，两行相加才是总梯度。'}}</caption><thead><tr><th scope="col">轨迹</th><th scope="col">奖励</th><th scope="col">相对奖励</th><th scope="col">计入步数</th><template v-if="mode==='reduction'"><th scope="col">回答均分贡献</th><th scope="col">token均分贡献</th></template></tr></thead>
          <tbody><tr v-for="r in account.rows" :key="r.index" :data-trace="r.index"><th scope="row">轨迹{{r.index}}</th><td data-col="reward">{{n(r.reward)}}</td><td data-col="advantage">{{n(r.advantage)}}</td><td data-col="length">{{r.length}}</td><template v-if="mode==='reduction'"><td data-col="sequence">{{n(r.sequenceGradient)}}</td><td data-col="token">{{n(r.tokenGradient)}}</td></template></tr></tbody></table>
      </div>
      <div class="gr-comparison" aria-live="polite">
        <article v-for="key in ['sequence','token']" :key="key" :data-reduction="key"><span class="gr-method">{{key==='sequence'?'每份回答均分':'每个有效token均分'}}</span><strong data-value="gradient">{{n(account[key+'Gradient'])}}</strong><span class="gr-direction" data-value="direction">{{direction(account[key+'Gradient'])}}</span><dl><div><dt>当前目标值</dt><dd data-value="objective">{{n(account[key+'Objective'])}}</dd></div><div><dt>一次更新后的theta</dt><dd data-value="after">{{n(account[key+'After'])}}</dd></div></dl></article>
      </div>
      <p class="gr-condition" data-value="condition">本次计入{{account.total}}步。{{includeEnvironment?'其中包含外部环境占位，这是故意的错误对照。':'外部环境占位不计入求和或分母。'}}两边都以0.1步长沿各自梯度上升；方向相同或相反都不等于真实任务质量更好。</p>
    </template>
    <footer><span>网页用解析式重算 · CPU包另有自动求导证据</span><button type="button" @click="reset">复位本例</button></footer>
  </section>
</template>

<style scoped>
.glm45-reward-lab{--gr-ink:#345c68;--gr-warm:#94512f;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--gr-ink);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0}.glm45-reward-lab header,.glm45-reward-lab footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--vp-c-text-2)}.gr-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--gr-ink)}.glm45-reward-lab h3{font-size:23px;line-height:1.5;margin:14px 0 18px}.glm45-reward-lab p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.gr-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:22px 0}.gr-wide{grid-column:1/-1}.glm45-reward-lab label,.gr-presets>span{display:block;font-size:13px;font-weight:600}.glm45-reward-lab select,.glm45-reward-lab input[type=text]{box-sizing:border-box;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:13px var(--vp-font-family-base)}.gr-presets>div{display:flex;gap:6px;margin-top:8px}.glm45-reward-lab button{min-height:44px;padding:9px 12px;border:1px solid var(--gr-ink);border-radius:3px;background:var(--vp-c-bg);color:var(--gr-ink);font:600 13px var(--vp-font-family-base);cursor:pointer}.glm45-reward-lab .gr-mask{display:flex;align-items:center;gap:10px;min-height:44px;font-weight:500;line-height:1.7}.gr-mask input{width:18px;height:18px;flex:none;accent-color:var(--gr-ink)}.gr-disabled{color:var(--vp-c-text-2)}.glm45-reward-lab .gr-note{font-size:12px;color:var(--vp-c-text-2)}.gr-centered{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:24px 0;padding:18px 0;border-block:1px solid var(--vp-c-divider)}.gr-centered span{font-size:12px}.gr-centered strong{display:block;font:600 25px/1.6 var(--vp-font-family-mono);color:var(--gr-ink)}.gr-centered p{grid-column:1/-1;margin:0;font-size:12px}.gr-comparison{display:grid;grid-template-columns:1fr 1fr;gap:1px;border:1px solid var(--vp-c-divider);background:var(--vp-c-divider);margin:24px 0}.gr-comparison article{min-width:0;padding:18px 14px;background:var(--vp-c-bg)}.gr-method{font-size:13px;font-weight:600}.gr-comparison strong{display:block;font:600 27px/1.8 var(--vp-font-family-mono);color:var(--gr-ink);overflow-wrap:anywhere}.gr-direction{font-size:13px;color:var(--gr-warm)}.gr-comparison dl{margin:16px 0 0}.gr-comparison dl div{padding-top:8px;border-top:1px solid var(--vp-c-divider);margin-top:8px}.gr-comparison dt{font-size:12px;color:var(--vp-c-text-2)}.gr-comparison dd{margin:4px 0 0;font:13px var(--vp-font-family-mono);overflow-wrap:anywhere}.gr-scroll{max-width:100%;overflow:auto;margin:22px 0}.glm45-reward-lab table{display:table;width:100%;margin:0;border-collapse:collapse;white-space:nowrap;font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-mono)}.glm45-reward-lab caption{text-align:left;white-space:normal;padding:0 0 12px;color:var(--vp-c-text-2);font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-base)}.glm45-reward-lab :is(td,th){width:auto;min-width:0;padding:10px 8px;border:1px solid var(--vp-c-divider);text-align:right}.glm45-reward-lab th:first-child{text-align:left;font-family:var(--vp-font-family-base)}.glm45-reward-lab tr,.glm45-reward-lab tr:nth-child(2n){background:var(--vp-c-bg)}.gr-condition{border-left:3px solid var(--gr-warm);padding-left:12px}.gr-error{padding:12px;border:1px solid var(--gr-warm)}.glm45-reward-lab footer{margin-top:22px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}.glm45-reward-lab :is(select,input,button,.gr-scroll):focus-visible{outline:3px solid var(--gr-ink);outline-offset:3px}
:global(.dark .glm45-reward-lab){--gr-ink:#9acbd6;--gr-warm:#e7b78f}
@media(max-width:640px){.glm45-reward-lab{padding:18px 14px}.glm45-reward-lab h3{font-size:20px}.gr-controls,.gr-comparison{grid-template-columns:1fr}.glm45-reward-lab :is(td,th){padding:8px 6px}}
</style>
