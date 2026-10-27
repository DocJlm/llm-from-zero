<script setup>
import {computed,ref,useId} from 'vue'
import {RATIOS,account,trajectory,decimal as n,direction} from '../utils/glm5-async.mjs'
const props=defineProps({mode:{type:String,default:'gradient'}}),uid=useId()
const p=ref('0.1'),ratio=ref(1),advantage=ref(1),retokenized=ref(false),oldest=ref(5),validCount=ref(3)
const result=computed(()=>account(p.value,ratio.value,advantage.value)),trace=computed(()=>trajectory(retokenized.value,oldest.value,validCount.value))
function reset(){p.value='0.1';ratio.value=1;advantage.value=1;retokenized.value=false;oldest.value=5;validCount.value=3}
</script>

<template>
  <section class="glm5-lab" :data-glm5-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="g5-kicker">{{mode==='gradient'?'01 / 前向数值与更新方向':'02 / 轨迹留下了什么'}}</span><span>原创CPU实验的解析演示</span></header>
    <h3 :id="uid+'-title'">{{mode==='gradient'?'同一个数值，为什么走向两边？':'保住编号，再看版本与分母'}}</h3>
    <template v-if="mode==='gradient'">
      <p>固定一个已采样动作，改变它的当前概率、与旧概率的比值和优势。下面都最大化目标，沿logit梯度上升一步，步长0.01；不是五个模型的训练成绩。</p>
      <div class="g5-controls">
        <div><label :for="uid+'-p'">当前动作概率 p</label><input :id="uid+'-p'" v-model="p" type="text" inputmode="decimal" :aria-invalid="!result.valid" :aria-describedby="uid+'-help'"></div>
        <div><label :for="uid+'-ratio'">概率比 r</label><select :id="uid+'-ratio'" v-model="ratio"><option v-for="r in RATIOS" :key="r" :value="r">{{r}}</option></select></div>
        <div><label :for="uid+'-advantage'">优势 A</label><select :id="uid+'-advantage'" v-model="advantage"><option :value="1">+1：比基线好</option><option :value="-1">−1：比基线差</option></select></div>
      </div>
      <p :id="uid+'-help'" class="g5-note">p可填0.01至0.49，让所有预设比值下的旧概率q=p/r都在0与1之间。硬mask只保留0.8&lt;r&lt;1.28，等号也排除。</p>
      <div class="g5-presets"><button type="button" @click="p='0.1'">p = 0.1</button><button type="button" @click="p='0.4'">p = 0.4</button></div>
      <p v-if="!result.valid" class="g5-alert" role="alert">{{result.error}}</p>
      <template v-else>
        <div class="g5-focus" aria-live="polite"><div><span>采样时的旧概率 q</span><strong data-value="q">{{n(result.q)}}</strong></div><div><span>此刻是否保留硬mask贡献</span><strong class="g5-word" data-value="inside">{{result.inside?'保留':'归零'}}</strong></div></div>
        <div class="g5-scroll" role="region" tabindex="0" aria-label="五种目标与梯度对照，可横向滚动">
          <table><caption>正梯度提高该动作概率，负梯度降低。条形以中线为零点，数值保留六位小数。</caption><thead><tr><th scope="col">计算方式</th><th scope="col">当前目标值</th><th scope="col">logit梯度</th><th scope="col">一步后的概率</th></tr></thead>
            <tbody><tr v-for="row in result.rows" :key="row.id" :data-method="row.id"><th scope="row">{{row.label}}</th><td data-col="objective">{{n(row.objective)}}</td><td><strong data-col="gradient">{{n(row.gradient)}}</strong><div class="g5-axis" aria-hidden="true"><i :class="{'g5-negative':row.gradient<0}" :style="{width:(Math.abs(row.gradient)/result.maxGradient*50)+'%',left:(row.gradient>=0?'50%':'auto'),right:(row.gradient<0?'50%':'auto')}" /></div></td><td><strong data-col="after">{{n(row.after)}}</strong><small data-col="direction">{{direction(row.gradient)}}</small></td></tr></tbody></table>
        </div>
        <p class="g5-condition" data-value="condition">{{result.condition}}</p>
        <p class="g5-note">字面乘积是诊断对照，不代表作者真实实现。PPO边界使用本实现的分支导数；网页没有在不可导点用中心差分判断对错。</p>
      </template>
    </template>
    <template v-else>
      <p>三块记录分别检查token对齐、陈旧轨迹与补组。它们是独立例子；通过其中一项，不能代替另外两项。</p>
      <article class="g5-trace-block"><h4>01 · 看到的文字相同，动作却变了</h4>
        <label class="g5-check"><input v-model="retokenized" type="checkbox">故意只保留文字，再重新分词</label>
        <div class="g5-token-line"><span>显示文字 <b>ab!</b></span><span>输入编号 <b data-value="tokens">[{{trace.tokens.join(', ')}}]</b></span><span>原始mask <b>[1, 1, 0]</b></span></div>
        <p class="g5-note">自造词表：1=a，2=b，3=ab，4=!。原log-probability记录是[-1, −1.4, 空]，最后一项是环境观察。本例不运行GLM分词器。</p>
        <p class="g5-condition" data-value="alignment">{{trace.aligned?'三个位置对齐：两次模型动作与一次环境观察均保留原编号。':'无法贴回：重分词只剩两个位置，旧概率与mask仍有三个位置。'}}</p>
      </article>
      <article class="g5-trace-block"><h4>02 · 最新片段很新，最早片段呢？</h4>
        <label :for="uid+'-oldest'">轨迹最旧的权重版本</label><select :id="uid+'-oldest'" v-model="oldest"><option :value="5">版本5：超过阈值</option><option :value="6">版本6：恰好在阈值</option><option :value="9">版本9：新轨迹</option></select>
        <p class="g5-note">当前版本10，容许差距4；本轨迹使用过[{{trace.versions.join(', ')}}]，按最旧版本判断。</p>
        <div class="g5-focus"><div><span>最旧版本落后</span><strong data-value="age">{{trace.age}}</strong></div><div><span>严格超过4才丢弃</span><strong class="g5-word" data-value="stale">{{trace.drop?'丢弃':'保留'}}</strong></div></div>
      </article>
      <article class="g5-trace-block"><h4>03 · 凑齐四行，不等于采样四次</h4>
        <label :for="uid+'-valid'">四条中有效的独立轨迹</label><select :id="uid+'-valid'" v-model="validCount"><option v-for="v in [4,3,2,0]" :key="v" :value="v">{{v}}条</option></select>
        <p class="g5-note">第一条奖励1，其余0。有效数超过半组才保留；缺一条时，本例重复第一条。论文未在该段规定具体重复策略。</p>
        <dl class="g5-ledger"><div><dt>有效奖励</dt><dd data-value="rewards">[{{trace.rewards.join(', ')}}]</dd></div><div><dt>补齐后的奖励</dt><dd data-value="padded">{{trace.kept?'['+trace.padded.join(', ')+']':'整组丢弃'}}</dd></div><div><dt>原有效奖励均值</dt><dd data-value="mean">{{n(trace.mean)}}</dd></div><div><dt>保留组的奖励均值</dt><dd data-value="paddedMean">{{n(trace.paddedMean)}}</dd></div><div><dt>保留行数 / 独立轨迹数</dt><dd><span data-value="rowsAfter">{{trace.rowsAfter}}</span> / <span data-value="uniqueAfter">{{trace.uniqueAfter}}</span></dd></div></dl>
        <p class="g5-condition" data-value="group">{{trace.kept?'记录行数与独立轨迹数分开统计；重复哪一条，还会影响平均奖励。':'有效数没有超过半组，按本规则丢弃。没有保留组时，组内均值无定义。'}}</p>
      </article>
    </template>
    <footer><span>网页解析计算 · CPU程序可下载复算</span><button type="button" @click="reset">复位本例</button></footer>
  </section>
</template>

<style scoped>
.glm5-lab{--g5-ink:#36596e;--g5-red:#98502f;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--g5-ink);border-radius:4px;background:var(--vp-c-bg-soft);min-width:0;color:var(--vp-c-text-1)}.glm5-lab header,.glm5-lab footer{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;color:var(--vp-c-text-2);font-size:12px}.g5-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--g5-ink)}.glm5-lab h3{font-size:23px;line-height:1.5;margin:14px 0}.glm5-lab h4{font-size:16px;line-height:1.7;margin:0 0 15px}.glm5-lab p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.glm5-lab .g5-note{font-size:12px;color:var(--vp-c-text-2)}.g5-controls{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:22px 0}.glm5-lab label{display:block;font-size:13px;font-weight:600}.glm5-lab select,.glm5-lab input[type=text]{width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:14px var(--vp-font-family-base);box-sizing:border-box}.glm5-lab button{min-height:44px;padding:9px 12px;border:1px solid var(--g5-ink);border-radius:3px;background:var(--vp-c-bg);color:var(--g5-ink);font:600 13px var(--vp-font-family-base);cursor:pointer}.g5-presets{display:flex;gap:10px}.g5-focus{display:grid;grid-template-columns:1fr 1fr;gap:1px;margin:22px 0;background:var(--vp-c-divider);border:1px solid var(--vp-c-divider)}.g5-focus>div{padding:16px;background:var(--vp-c-bg);min-width:0}.g5-focus span{font-size:12px;color:var(--vp-c-text-2)}.g5-focus strong{display:block;font:600 calc(var(--ev-table-unit) * 26)/1.8 var(--vp-font-family-mono);color:var(--g5-ink);overflow-wrap:anywhere}.g5-focus .g5-word{font-family:var(--vp-font-family-base);font-size:22px}.g5-scroll{max-width:100%;overflow:auto;margin:24px 0}.glm5-lab table{display:table;width:100%;min-width:520px;margin:0;border-collapse:collapse;white-space:nowrap;font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-mono)}.glm5-lab caption{white-space:normal;text-align:left;padding-bottom:12px;color:var(--vp-c-text-2);font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-base)}.glm5-lab :is(th,td){padding:12px 10px;border:1px solid var(--vp-c-divider);text-align:right;width:auto;min-width:0}.glm5-lab th:first-child{text-align:left;font-family:var(--vp-font-family-base);max-width:190px;white-space:normal}.glm5-lab tr,.glm5-lab tr:nth-child(2n){background:var(--vp-c-bg)}.glm5-lab td strong{font-weight:600;color:var(--g5-ink)}.glm5-lab td small{display:block;font:calc(var(--ev-table-unit) * 11)/1.8 var(--vp-font-family-base);color:var(--vp-c-text-2)}.g5-axis{position:relative;height:8px;margin-top:8px;background:var(--vp-c-divider);min-width:92px}.g5-axis:after{position:absolute;content:'';left:50%;top:-2px;height:12px;border-left:1px solid var(--vp-c-text-2)}.g5-axis i{display:block;position:absolute;height:8px;background:var(--g5-ink)}.g5-axis .g5-negative{background:var(--g5-red)}.g5-condition{border-left:3px solid var(--g5-red);padding-left:12px}.g5-alert{padding:12px;border:1px solid var(--g5-red)}.g5-trace-block{padding:22px 0;border-top:1px solid var(--vp-c-divider);margin-top:22px}.glm5-lab .g5-check{display:flex;gap:10px;align-items:center;min-height:44px;font-weight:500;line-height:1.8}.g5-check input{width:18px;height:18px;flex:none;accent-color:var(--g5-ink)}.g5-token-line{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0;font-size:13px}.g5-token-line b{font-family:var(--vp-font-family-mono)}.g5-ledger{margin:22px 0}.g5-ledger>div{display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid var(--vp-c-divider);padding:10px 0;font-size:calc(var(--ev-table-unit) * 13);line-height:1.8}.g5-ledger dt{color:var(--vp-c-text-2)}.g5-ledger dd{margin:0;font-family:var(--vp-font-family-mono);text-align:right}.glm5-lab footer{padding-top:18px;margin-top:24px;border-top:1px solid var(--vp-c-divider)}.glm5-lab :is(input,select,button,.g5-scroll):focus-visible{outline:3px solid var(--g5-ink);outline-offset:3px}
:global(.dark .glm5-lab){--g5-ink:#9fc7dc;--g5-red:#eab18a}
@media(max-width:640px){.glm5-lab{padding:18px 14px}.glm5-lab h3{font-size:20px}.g5-controls,.g5-focus{grid-template-columns:1fr}.g5-ledger>div{flex-wrap:wrap}.g5-ledger dd{width:100%;text-align:left}.glm5-lab :is(td,th){padding:10px 8px}}
</style>
