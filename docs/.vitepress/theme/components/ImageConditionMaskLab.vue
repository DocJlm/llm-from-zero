<script setup>
import {ref,computed,useId} from 'vue'
import {PAPER_GROUPS,PAPER_MASK,paperVisibility,PUBLISHED_TOKENS,publishedMask,publishedVisibility,LAB_GROUPS,LAB_GROUP_MASK,DEMO_TIMES,labVisibility} from '../utils/image-generation.mjs'
const props=defineProps({initialMode:{type:String,default:'lab'}}),uid=useId()
const mode=ref(props.initialMode),paperQuery=ref(4),publishedQuery=ref(22),phase=ref('later'),condition=ref('clean'),moment=ref(1),policy=ref('auto'),labQuery=ref(3),textValid=ref(5)
const paper=computed(()=>paperVisibility(paperQuery.value)),published=computed(()=>publishedVisibility({query:publishedQuery.value,phase:phase.value})),lab=computed(()=>labVisibility({condition:condition.value,moment:moment.value,policy:policy.value,query:labQuery.value,textValid:textValid.value}))
const pubMask=publishedMask(),groupLabels=computed(()=>mode.value==='paper'?PAPER_GROUPS:LAB_GROUPS),groupMask=computed(()=>mode.value==='paper'?PAPER_MASK:LAB_GROUP_MASK),selectedGroup=computed(()=>mode.value==='paper'?paperQuery.value:labQuery.value)
const groupAllowed=computed(()=>mode.value==='paper'?paper.value.allowed:lab.value.allowedGroups)
const pair=a=>a===null?'空条件 ∅':a.map(n=>n.toFixed(4).replace(/0+$/,'').replace(/\.$/,'')).join('，')
function chooseGroup(i){if(mode.value==='paper')paperQuery.value=i;else labQuery.value=i}
function reset(){mode.value=props.initialMode;paperQuery.value=4;publishedQuery.value=22;phase.value='later';condition.value='clean';moment.value=1;policy.value='auto';labQuery.value=3;textValid.value=5}
</script>
<template>
 <section class="branch-lab image-mask" data-image-mask :aria-labelledby="uid+'-title'">
  <header><span>02 / 先问谁能读取谁</span><small>三种规则分开查看 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">条件图没变，前面的计算能留下吗？</h3>
  <label class="mask-mode" :for="uid+'-mode'">选择要解释的对象<select :id="uid+'-mode'" v-model="mode" data-control="mode"><option value="paper">论文：多图训练的块级示意</option><option value="published">公开代码：27位置生成夹具</option><option value="lab">Lab151：137位置的原创模型</option></select></label>
  <template v-if="mode==='paper'">
   <p>G是加噪生成槽，C是另放的干净条件。点一个查询组，看它允许读哪些组。表格压缩了组内位置，不是完整token矩阵。</p>
   <div class="branch-actions" role="group" aria-label="论文示意查询组"><button v-for="(label,i) in PAPER_GROUPS" :key="i" type="button" :aria-pressed="paperQuery===i" :data-query="i" @click="chooseGroup(i)">{{label}}</button></div>
  </template>
  <template v-else-if="mode==='published'">
   <p>固定代码夹具把干净条件VAE、ViT及当前生成图装进27个位置。条件联合块为7–13，当前图像块为22–25。</p>
   <div class="branch-controls"><label :for="uid+'-phase'">采样阶段<select :id="uid+'-phase'" v-model="phase" data-control="phase"><option value="first">首步：计算全序列</option><option value="later">后续：更新当前生成部分</option></select></label><label :for="uid+'-pubquery'">查看一个查询位置<select :id="uid+'-pubquery'" v-model.number="publishedQuery" data-control="published-query"><option v-for="(label,i) in PUBLISHED_TOKENS" :key="i" :value="i">{{label}}</option></select></label></div>
   <div class="pub-strip" aria-label="27位置组成"><span>0–6<br>文字/边界</span><span class="condition-piece">7–13<br>条件联合块</span><span>14–18<br>过渡前缀</span><span class="dynamic-piece">19–21<br>时间等控制</span><span class="dynamic-piece">22–25<br>当前图像</span><span>26<br>结束</span></div>
   <div class="branch-metrics" aria-live="polite"><div><span>本步更新查询</span><strong data-value="updated">{{published.updatedQueries.length}} / 27</strong></div><div><span>稳定前缀位置</span><strong>19</strong></div><div><span>选中查询可读键</span><strong data-value="visible-keys">{{published.allowed.length}}</strong></div></div>
   <p class="branch-condition" data-value="published-status">{{phase==='first'?'首步计算全部27行。':publishedQuery<19?'该位置属于稳定前缀，后续不重新计算这一行。':publishedQuery===26?'结束标记不在后续更新查询中，当前图像也不读取它。':'这一行属于当前控制或图像部分，后续需要更新。'}} 后续更新19–25共7行；26号不能混算成稳定前缀。</p>
   <p class="mask-readable" data-value="allowed-list">{{publishedQuery}}号查询可读取：<b>{{published.allowed.join('、')}}</b></p>
   <details><summary>展开27位置的完整可见性矩阵</summary><div class="branch-scroll pub-table" tabindex="0" aria-label="27位置矩阵，可横向滚动"><table><caption>行是查询，列是键。1允许，0禁止；选中行加粗。</caption><thead><tr><th scope="col">Q＼K</th><th v-for="i in 27" :key="i" scope="col">{{i-1}}</th></tr></thead><tbody><tr v-for="(row,i) in pubMask" :key="i" :class="{picked:i===publishedQuery}"><th scope="row">{{i}}</th><td v-for="(v,j) in row" :key="j" :class="{allowed:v===1}" :aria-label="`${i}读${j}：${v?'允许':'禁止'}`">{{v}}</td></tr></tbody></table></div></details>
   <p class="branch-note">矩阵已与固定源码的小规模记录逐格核对，词元ID与预分词文字是透明夹具。生成辅助函数采用因果规则加图像方块；它不是论文多Gen训练掩码，训练入口另接外部mask。</p>
  </template>
  <template v-else>
   <p>前缀是8个指令槽与64个条件图位置；动态段是1个时间位置与64个生成位置。点查询组，再改变条件和时刻。</p>
   <div class="branch-controls"><label :for="uid+'-condition'">条件来源<select :id="uid+'-condition'" v-model="condition" data-control="condition"><option value="clean">干净原图</option><option value="noisy">随当前时间加噪的原图</option><option value="text">只给指令，使用空条件</option></select></label><label :for="uid+'-policy'">前缀处理<select :id="uid+'-policy'" v-model="policy" data-control="policy"><option value="auto">跟随条件是否变化</option><option value="keep">强行沿用首时刻前缀</option></select></label><label :for="uid+'-text'">有效指令槽<select :id="uid+'-text'" v-model.number="textValid" data-control="text-valid"><option :value="5">5有效 + 3填充（改色示例）</option><option :value="6">6有效 + 2填充（添加示例）</option></select></label></div>
   <div class="branch-actions" role="group" aria-label="手算三个时刻"><button v-for="(t,i) in DEMO_TIMES" :key="i" type="button" :aria-pressed="moment===i" :data-moment="i" @click="moment=i">t={{t}}</button></div>
   <div class="condition-values" aria-live="polite"><div><span>这个时刻应提供的条件</span><output data-value="current-condition">{{pair(lab.current)}}</output></div><div><span>所选策略采用的条件</span><output data-value="used-condition">{{pair(lab.used)}}</output></div></div>
   <p class="branch-note">只用两个手写数说明条件变化：原图值(0.25,−0.5)，固定噪声(1,−1)，加噪条件为(1−t)原图+t噪声。空条件用∅表示，不冒充训练后的向量。这三个时刻只是采样路径中的示意点。</p>
   <div class="branch-actions" role="group" aria-label="Lab151查询组"><button v-for="(label,i) in LAB_GROUPS" :key="i" type="button" :aria-pressed="labQuery===i" :data-query="i" @click="chooseGroup(i)">{{label}}</button></div>
   <div class="branch-metrics" aria-live="polite"><div><span>该策略重算的查询</span><strong data-value="updated">{{lab.updatedQueries}} / 137</strong></div><div><span>选中组可读的有效键</span><strong data-value="visible-keys">{{lab.visibleKeys}}</strong></div><div><span>条件前缀是否稳定</span><strong data-value="stable">{{lab.stablePrefix?'稳定':'随时间改变'}}</strong></div></div>
   <p :class="['branch-condition',{'invalid-reuse':lab.invalidReuse}]" data-value="cache-status">{{lab.invalidReuse?'这次沿用了错误的旧前缀：条件已变，必须重新计算。':moment===0?'初始时刻还没有可用缓存，先计算137个位置。':lab.cacheUsed?'前缀不变，后续只重算65个动态查询。':'条件随时间改变，本步需要重算137个位置。'}}</p>
  </template>
  <template v-if="mode!=='published'">
   <div class="branch-scroll group-table" tabindex="0" aria-label="块级可见性矩阵"><table><caption>行读取列：1允许，0禁止；组内细节见下方说明。</caption><thead><tr><th scope="col">查询＼键</th><th v-for="(label,i) in groupLabels" :key="i" scope="col">{{label}}</th></tr></thead><tbody><tr v-for="(row,i) in groupMask" :key="i" :class="{picked:i===selectedGroup}"><th scope="row">{{groupLabels[i]}}</th><td v-for="(v,j) in row" :key="j" :class="{allowed:v===1}" :aria-label="`${groupLabels[i]}读${groupLabels[j]}：${v?'允许':'禁止'}`">{{v}}</td></tr></tbody></table></div>
   <p class="mask-readable" aria-live="polite" data-value="allowed-list">{{groupLabels[selectedGroup]}}可读取：<b>{{groupAllowed.map(i=>groupLabels[i]).join('、')}}</b></p>
   <p v-if="mode==='paper'" class="branch-note">较早的加噪G1不成为后续条件；后续读取另放的干净C1。该表只解释报告的训练规则，不是从公开生成函数导出的完整矩阵。</p>
   <p v-else class="branch-note">文字与条件图前缀彼此可见，但不读动态段；时间与生成图读取全部有效位置。填充槽作为键屏蔽，所以可读键少于137。Lab151的时间位置能读整张当前图，与上面的公开代码夹具不同。</p>
  </template>
  <div class="branch-actions"><button type="button" @click="reset">恢复这页的起点</button></div>
 </section>
</template>
<style scoped>
.image-mask{--ink:#27677a;border-top:3px solid var(--ink)}.dark .image-mask{--ink:#9ed0df}.mask-mode{display:flex;flex-direction:column;gap:.4rem;margin:1rem 0;font-size:.85rem;font-weight:600}.mask-mode select{font:inherit;font-weight:400;padding:.6rem .35rem;background:var(--vp-c-bg);color:var(--vp-c-text-1);border:1px solid var(--vp-c-divider);border-radius:7px;width:100%;min-width:0}.pub-strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.4rem;margin:1rem 0}.pub-strip span{font-size:.78rem;line-height:1.7;padding:.5rem;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);text-align:center;min-width:0}.pub-strip .condition-piece{border:2px solid var(--ink)}.pub-strip .dynamic-piece{border:2px dashed var(--ink)}.image-mask .picked{font-weight:700;outline:2px solid var(--ink);outline-offset:-2px}.image-mask td.allowed{background:var(--vp-c-brand-soft);color:var(--vp-c-text-1)}.image-mask .group-table table{min-width:480px}.image-mask .group-table :is(th,td){white-space:normal;text-align:center;min-width:3.8rem}.image-mask .group-table th:first-child{min-width:6rem}.pub-table table{min-width:900px;table-layout:fixed}.pub-table :is(th,td){text-align:center;min-width:0;padding:.3rem .15rem;font-size:calc(var(--ev-table-unit) * 11.52)}.pub-table th:first-child{width:3.4rem;text-align:center}.mask-readable{font-size:.85rem;overflow-wrap:anywhere;line-height:1.9}.condition-values{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.5rem}.condition-values>div{padding:.75rem;background:var(--vp-c-bg);border-bottom:2px solid var(--ink);min-width:0}.condition-values span{display:block;font-size:.78rem;color:var(--vp-c-text-2)}.condition-values output{display:block;font-family:var(--vp-font-family-mono);font-size:1rem;line-height:1.9;overflow-wrap:anywhere}.invalid-reuse{border-left-color:#b85b08}.dark .invalid-reuse{border-left-color:#f3b874}.image-mask details{font-size:.82rem}@media(max-width:500px){.condition-values{grid-template-columns:1fr}.pub-strip{grid-template-columns:repeat(2,minmax(0,1fr))}.image-mask .group-table :is(th,td){font-size:calc(var(--ev-table-unit) * 12)}.image-mask .branch-actions button{font-size:.8rem}}
</style>
