<script setup>
import {computed,ref,useId} from 'vue'
import {P_VALUES,K_VALUES,pool,curriculum,decimal as n,percent,budgetPercent} from '../utils/glmv-curriculum.mjs'
const props=defineProps({mode:{type:String,default:'pool'}}),uid=useId()
const p=ref(.5),k=ref(4),attempts=ref('10'),step=ref(1)
const result=computed(()=>pool(p.value,k.value,attempts.value))
const schedule=computed(()=>curriculum(k.value,step.value))
function compare(chance) {
  p.value=chance
  k.value=4
  attempts.value='128'
}
function reset(){p.value=.5;k.value=4;attempts.value='10';step.value=1}
</script>

<template>
  <section class="glmv-lab" :data-glmv-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="gv-kicker">{{mode==='pool'?'01 / 从一组到一批':'02 / 谁留下，下一轮采多少'}}</span><span>独立二元答案 · 原创概率实验</span></header>
    <h3 :id="uid+'-title'">{{mode==='pool'?'平均够用，实际就能凑齐吗？':'筛样以后，领域比例悄悄变了'}}</h3>
    <p>{{mode==='pool'?'同一道题采K份回答。全对或全错的组没有相对奖励差异。目标是凑齐8个有差异的组；这里的“有差异”不保证梯度有用。':'A、B、C、D四个领域的尝试各占25%，单份获奖概率分别是0、0.1、0.5、0.9。只保留有对有错的组，观察剩下的比例。'}}</p>
    <div v-if="mode==='pool'" class="gv-sheets">
      <p>每题答四次，试 128 组。按下按钮，对比两张卷。</p>
      <div class="gv-buttons" role="group" aria-label="切换题单示例">
        <button v-for="item in [{label:'甲卷',p:0.5},{label:'乙卷难题',p:0.25},{label:'乙卷易题',p:0.75}]"
          :key="item.p" type="button" :aria-pressed="p===item.p && k===4 && attempts==='128'"
          @click="compare(item.p)">{{item.label}}</button>
      </div>
      <p class="gv-note">选乙卷时，每次只看一种题。把难题和易题的两次结果各取一半，就能算出整张乙卷的期望。</p>
    </div>
    <div class="gv-controls">
      <div v-if="mode==='pool'"><label :for="uid+'-p'">单份获奖概率 p</label><select :id="uid+'-p'" v-model="p"><option v-for="v in P_VALUES" :key="v" :value="v">{{v}}</option></select></div>
      <div><label :for="uid+'-k'">同题回答数 K</label><select :id="uid+'-k'" v-model="k"><option v-for="v in K_VALUES" :key="v" :value="v">{{v}}份</option></select></div>
      <div v-if="mode==='pool'"><label :for="uid+'-m'">尝试多少组 M</label><input :id="uid+'-m'" v-model="attempts" type="text" inputmode="numeric" :aria-invalid="!result.valid" :aria-describedby="uid+'-help'"></div>
    </div>
    <template v-if="mode==='pool'">
      <p :id="uid+'-help'" class="gv-note">M可填1至128。单组成功率已知且各组独立；真实模型还会有估计误差、相关性和难度漂移。</p>
      <p v-if="!result.valid" role="alert" class="gv-alert">{{result.error}}</p>
      <template v-else>
        <div class="gv-histogram" tabindex="0" role="img" :aria-label="'组内正确份数的概率分布：'+result.histogram.map(b=>b.correct+'份为'+percent(b.probability)).join('，')">
          <div v-for="b in result.histogram" :key="b.correct" class="gv-bin" :class="{'gv-retained':b.retained}"><span>{{percent(b.probability)}}</span><div class="gv-track"><i :style="{'--share':(b.probability*100)+'%'}" /></div><strong>{{b.correct}}份对</strong></div>
        </div>
        <p class="gv-note">蓝色：有对有错，可保留。灰色：全对或全错。条形越长，对应的概率越大。</p>
        <div class="gv-metrics" aria-live="polite"><div><span>单组保留概率 q</span><strong data-value="q">{{percent(result.q)}}</strong></div><div><span>平均保留组数</span><strong data-value="expected">{{n(result.expected)}}</strong></div><div><span>预计对错各半的组数</span><strong data-value="balanced">{{n(result.balancedExpected)}}</strong></div><div><span>凑齐至少8组的概率</span><strong data-value="probability">{{budgetPercent(result)}}</strong></div></div>
        <dl class="gv-ledger"><div><dt>按期望凑8组的预算</dt><dd data-value="expectation-budget">{{result.expectationBudget===null?'任何有限预算都不够':result.expectationBudget+'组'}}</dd></div><div><dt>凑齐概率达到95%的最少预算</dt><dd data-value="min95">{{result.min95===null?'128组内无法达到':result.min95+'组'}}</dd></div><div><dt>平均每个保留组要生成的答案</dt><dd data-value="answers">{{n(result.answersPerRetained)}}{{result.answersPerRetained===null?'':'份'}}</dd></div></dl>
        <div class="gv-buttons"><span>比较同一问题的预算：</span><button type="button" @click="attempts='10'">尝试10组</button><button type="button" @click="attempts='11'">尝试11组</button></div>
        <p class="gv-condition" data-value="condition">{{result.q===0?'当前没有可保留组：K=1或回答总是全对/全错时，多尝试也不能产生组内差异。':'期望组数与凑齐概率回答不同问题。达到95%也不是必然成功，更不是模型评测的置信区间。'}}</p>
      </template>
    </template>
    <template v-else>
      <div class="gv-domains" aria-live="polite"><div v-for="d in schedule.domains" :key="d.name" class="gv-domain" :data-domain="d.name"><div><strong>领域{{d.name}}</strong><span>p={{d.p}}，保留概率{{percent(d.q)}}</span><b data-value="share">{{percent(d.share)}}</b></div><div class="gv-domain-track"><i :style="{width:((d.share??0)*100)+'%'}" /></div></div></div>
      <p class="gv-condition" data-value="condition">{{schedule.defined?'上方是保留组中的期望占比，不是一次采样的固定配额。领域A消失了，不能因此认定它不值得学习。':'所有组都被丢弃，保留占比无定义；四个0%会掩盖分母为零的问题。'}}</p>
      <h4>下一轮的预算，平滑哪个量？</h4>
      <p>下面是独立的六轮有效率记录，不由上面的K推算。初始倍率2、EMA新观测权重1/2；原始倍率先限8。有效率为0时原式无定义，教学程序先采用上限8。</p>
      <label :for="uid+'-step'">查看哪轮观测后的预算</label><select :id="uid+'-step'" v-model="step"><option v-for="r in schedule.trace" :key="r.step" :value="r.step">第{{r.step}}轮：有效率{{percent(r.observed)}}</option></select>
      <div class="gv-metrics gv-two" aria-live="polite"><div><span>先取倍率，再EMA</span><strong data-value="ratio">{{n(schedule.selected.ratio)}}</strong><small>下一轮尝试<span data-value="attempts">{{schedule.selected.attempts}}</span>组</small></div><div><span>先EMA有效率，再取倒数</span><strong data-value="inverse">{{n(schedule.selected.inverse)}}</strong><small>另一种调度，不是同一公式</small></div></div>
      <p class="gv-note" data-value="cap">{{schedule.selected.capped?'本轮有效率为0，原始倍率无定义；已显式进入教学上限分支。':'本轮原始倍率为'+n(schedule.selected.raw)+'，没有触发教学上限。'}}这些系数与边界处理是本书选择，论文没有公开完整设置。</p>
    </template>
    <footer><span>网页解析式与CPU精确分数核对 · 不生成模型回答</span><button type="button" @click="reset">复位本例</button></footer>
  </section>
</template>

<style scoped>
.glmv-lab{--gv-blue:#315f74;--gv-warm:#99532f;border:1px solid var(--vp-c-divider);border-top:4px solid var(--gv-blue);border-radius:4px;background:var(--vp-c-bg-soft);padding:26px;margin:32px 0;min-width:0;color:var(--vp-c-text-1)}.glmv-lab header,.glmv-lab footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;color:var(--vp-c-text-2);font-size:12px}.gv-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--gv-blue)}.glmv-lab h3{font-size:23px;line-height:1.5;margin:14px 0}.glmv-lab h4{font-size:19px;margin:28px 0 12px}.glmv-lab p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.gv-controls{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:22px 0}.glmv-lab label{display:block;font-size:13px;font-weight:600;line-height:1.8}.glmv-lab select,.glmv-lab input{width:100%;min-height:44px;padding:10px;margin-top:8px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);color:inherit;border-radius:3px;font:14px var(--vp-font-family-base);box-sizing:border-box}.glmv-lab .gv-note{font-size:12px;color:var(--vp-c-text-2)}.gv-histogram{display:flex;gap:5px;overflow-x:auto;padding:8px 0 4px}.gv-bin{flex:1;min-width:54px;display:flex;align-items:center;flex-direction:column;font:10px/1.8 var(--vp-font-family-mono)}.gv-bin>span{height:22px;line-height:22px;white-space:nowrap}.gv-bin>strong{white-space:nowrap}.gv-track{flex:none;height:100px;width:100%;max-width:44px;display:flex;align-items:flex-end;border-bottom:1px solid var(--vp-c-divider);margin:5px 0}.gv-track i{width:100%;height:var(--share);background:var(--vp-c-text-3);min-height:0}.gv-retained .gv-track i{background:var(--gv-blue)}.gv-metrics{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:var(--vp-c-divider);border:1px solid var(--vp-c-divider);margin:22px 0}.gv-metrics>div{min-width:0;background:var(--vp-c-bg);padding:16px}.gv-metrics span{font-size:12px}.gv-metrics strong{display:block;font:600 26px/1.8 var(--vp-font-family-mono);color:var(--gv-blue);overflow-wrap:anywhere}.gv-metrics small{font-size:12px;color:var(--vp-c-text-2)}.gv-ledger{margin:24px 0}.gv-ledger>div{display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid var(--vp-c-divider);padding:10px 0;font-size:12px;line-height:1.8}.gv-ledger dt{color:var(--vp-c-text-2)}.gv-ledger dd{margin:0;text-align:right;font-weight:600}.gv-buttons{display:flex;flex-wrap:wrap;align-items:center;gap:10px;font-size:12px}.glmv-lab button{min-height:44px;padding:9px 12px;border:1px solid var(--gv-blue);border-radius:3px;background:var(--vp-c-bg);color:var(--gv-blue);font:600 13px var(--vp-font-family-base);cursor:pointer}.gv-condition{border-left:3px solid var(--gv-warm);padding-left:12px}.gv-alert{padding:12px;border:1px solid var(--gv-warm)}.gv-domains{display:grid;gap:18px;margin:26px 0}.gv-domain>div:first-child{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;font-size:12px;line-height:1.8}.gv-domain span{color:var(--vp-c-text-2)}.gv-domain b{margin-left:auto;color:var(--gv-blue);font-family:var(--vp-font-family-mono)}.gv-domain-track{margin-top:8px;height:10px;background:var(--vp-c-divider)}.gv-domain-track i{display:block;height:100%;background:var(--gv-blue)}.glmv-lab footer{margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}.glmv-lab :is(button,select,input,.gv-histogram):focus-visible{outline:3px solid var(--gv-blue);outline-offset:3px}
:global(.dark .glmv-lab){--gv-blue:#9bc9dc;--gv-warm:#edb58f}
@media(max-width:640px){.glmv-lab{padding:18px 14px}.glmv-lab h3{font-size:20px}.gv-controls{grid-template-columns:1fr}.gv-metrics{grid-template-columns:1fr}.gv-ledger>div{flex-wrap:wrap}.gv-ledger dd{width:100%;text-align:left}.gv-bin{min-width:54px}.gv-domain b{font-size:15px}}
.glmv-lab h3 { text-wrap: balance; word-break: keep-all; }
.glmv-lab .gv-note { text-wrap: pretty; }
.gv-sheets { margin-block: 1.1rem; }
.gv-sheets .gv-buttons { gap: .5rem; }
.gv-sheets button[aria-pressed="true"] { background: var(--gv-blue); color: var(--vp-c-bg); box-shadow: inset 0 0 0 2px var(--vp-c-bg); }
@media (max-width: 640px) {
  .gv-histogram { flex-direction: column; gap: 8px; }
  .gv-bin {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) 9ch;
    align-items: center;
    gap: 8px;
    font-size: 13px;
  }
  .gv-bin > strong { grid-area: 1 / 1; }
  .gv-bin > span { grid-area: 1 / 3; text-align: right; }
  .gv-track { grid-area: 1 / 2; height: 12px; max-width: none; border: 0; background: var(--vp-c-divider); }
  .gv-track i { height: 100%; width: var(--share); }
  .gv-buttons > span { flex-basis: 100%; }
}
</style>
