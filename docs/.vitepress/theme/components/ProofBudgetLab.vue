<script setup>
import { computed, ref, useId, watch } from 'vue'
import { actionLabel, budgetPresets, budgetRun, budgetView, counterLabels, phaseLabel, statusLabels, strategyLabels } from '../utils/proof-lab.mjs'
const uid=useId(),target=ref('D'),strategy=ref('lemmas'),preset=ref('standard'),cursor=ref(0)
const run=computed(()=>budgetRun(target.value,strategy.value,preset.value)),view=computed(()=>budgetView(run.value,cursor.value))
watch([target,strategy,preset],()=>{cursor.value=0},{flush:'sync'})
const featured=['candidates','verifier_calls','toy_char_tokens','rule_checks']
function reset(){target.value='D';strategy.value='lemmas';preset.value='standard';cursor.value=0}
</script>
<template>
  <section class="proof-lab" data-proof-budget :aria-labelledby="uid+'-title'">
    <header>02 / 总账跟着原题走 <span>原创程序的固定运行记录</span></header>
    <h3 :id="uid+'-title'">引理做完了，已经花掉的预算还在</h3>
    <p class="proof-note">同一组A → B → C → D规则。切换策略与上限，逐条查看真实保存的收费事件；这里没有运行语言模型。</p>
    <div class="proof-controls">
      <label :for="uid+'-target'">当前目标<select :id="uid+'-target'" v-model="target"><option value="D">D：可以推出</option><option value="H">H：条件不能推出</option></select></label>
      <label :for="uid+'-strategy'">提案策略<select :id="uid+'-strategy'" v-model="strategy"><option v-for="(label,id) in strategyLabels" :key="id" :value="id">{{label}}</option></select></label>
      <label :for="uid+'-preset'">根预算设置<select :id="uid+'-preset'" v-model="preset"><option v-for="p in budgetPresets" :key="p.id" :value="p.id">{{p.label}}</option></select></label>
    </div>
    <div class="proof-ledger-stats"><div v-for="key in featured" :key="key"><span>{{counterLabels[key]}}</span><strong :data-proof-spent="key">{{view.spent[key]}} <small>/ {{run.ledger.limits[key]}}</small></strong><div class="proof-meter" aria-hidden="true"><i :style="{width:(run.ledger.limits[key]?100*view.spent[key]/run.ledger.limits[key]:0)+'%'}"></i></div><span>剩余 <b :data-proof-remaining="key">{{view.remaining[key]}}</b></span></div></div>
    <label :for="uid+'-cursor'">已查看事件：{{cursor}} / {{run.ledger.events.length}}<input :id="uid+'-cursor'" v-model.number="cursor" type="range" min="0" :max="run.ledger.events.length" step="1" /></label>
    <div class="proof-actions"><button type="button" :disabled="cursor===0" @click="cursor--">上一步</button><button type="button" :disabled="cursor===run.ledger.events.length" @click="cursor++">下一步</button><button type="button" @click="cursor=run.ledger.events.length">查看最终记录</button><button type="button" @click="reset">重置为引理分解</button></div>
    <div class="proof-current-event" aria-live="polite"><span data-proof-phase>{{phaseLabel(view.phase)}}</span><strong data-proof-event>{{view.current?actionLabel(view.current.action):'尚未开始查看记录'}}</strong><p v-if="view.current?.accepted">本条合并了{{view.current.operations}}次相邻同类操作。<span v-for="(n,key) in view.current.delta" :key="key"> {{counterLabels[key]}} +{{n}}；</span></p><p v-else-if="view.current" class="proof-rejection" data-proof-exhausted>拒绝这笔收费：{{view.current.exhausted.map(k=>counterLabels[k]).join('、')}}不足。此前已发生的成本保留。</p><p v-else>按“下一步”查看一次收费。每一阶段仍使用同一个根账本。</p></div>
    <div class="proof-phase-table" role="region" aria-label="阶段账与根账对照" tabindex="0"><table><thead><tr><th>计数项</th><th>当前阶段</th><th>原题累计</th><th>根上限</th></tr></thead><tbody><tr v-for="(label,key) in counterLabels" :key="key"><th>{{label}}</th><td :data-proof-phase-count="key">{{view.phaseSpent[key]}}</td><td :data-proof-root-count="key">{{view.spent[key]}}</td><td>{{run.ledger.limits[key]}}</td></tr></tbody></table></div>
    <div class="proof-verdict" :class="{rejected:view.status==='unknown'}" role="status" aria-live="polite"><strong data-proof-budget-status>{{statusLabels[view.status]}}</strong><p v-if="view.status==='pending'">这里显示当前已经发生的成本；最后一个事件之前，不把中间引理算作原题完成。</p><p v-else-if="view.status==='unknown'">没有交出经过最终核验的证明或反模型。预算耗尽不意味着命题为假。</p><p v-else-if="view.status==='countermodel'">条件在这个赋值中成立，H为假，因此条件不蕴含H。</p><p v-else>完整证据已经重新核对，并支持原目标D。</p></div>
    <details class="proof-notes"><summary>这些计数包含什么？</summary><p>字符额度按规范JSON的Unicode字符数计，包含提交的证据与缓存，不是LLM tokenizer。rule_checks只数搜索侧规则适用性检查；验证器内部重放另有工作。当前阶段计数会改变，原题累计不会清零。相邻同阶段同类操作可合并为一条记录，操作次数仍保留。</p></details>
  </section>
</template>
<style scoped src="./proof-lab.css"></style>
