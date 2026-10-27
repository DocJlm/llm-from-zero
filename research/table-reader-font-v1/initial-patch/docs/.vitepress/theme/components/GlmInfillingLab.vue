<script setup>
import {computed,ref,useId} from 'vue'
import example from '../data/glm-blank-case.json'
import {buildLayout,flowExperiment,visibleKeys,tokenName} from '../utils/glm-infilling.mjs'
const props=defineProps({mode:{type:String,default:'layout'}}),uid=useId()
const order=ref('reverse'),query=ref(5),wrong=ref('correct'),layers=ref(2)
const layout=computed(()=>buildLayout(example,order.value==='reverse'?[1,0]:[0,1]))
const keys=computed(()=>visibleKeys(layout.value.mask,Number(query.value)))
const flow=computed(()=>flowExperiment(layout.value,wrong.value==='wrong',Number(layers.value)))
const signalPath=computed(()=>flow.value.path?.map(i=>`${i}（${tokenName(layout.value.inputs[i])}）`).join(' → '))
const title=computed(()=>props.mode==='layout'?'换补空顺序，哪些位置跟着变？':'只看当前这一行，能排除偷看吗？')
function reset(){order.value='reverse';query.value=5;wrong.value='correct';layers.value=2}
</script>

<template>
  <section class="glm-infilling-lab" :data-glm-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="glm-kicker">{{mode==='layout'?'01 / 输入与位置':'02 / 信息通路'}}</span><span>原创符号练习 · 不运行模型</span></header>
    <h3 :id="uid+'-title'">{{title}}</h3>
    <p v-if="mode==='layout'">原句是“小雨 把 红球 放进 箱子 里”。先遮住“红球”和“箱子 里”，再选择先补哪一空。每个词块都是教学符号，没有调用分词器。</p>
    <p v-else>只在未来输入位置6放一个值1，其他输入为0。每层对允许读取的位置取等权平均。我们追踪这个值能否传到当前位置5；这不是训练得到的注意力权重。</p>
    <div class="glm-controls">
      <div><label :for="uid+'-order'">片段生成顺序</label><select :id="uid+'-order'" v-model="order"><option value="reverse">先补箱子里，再补红球</option><option value="forward">先补红球，再补箱子里</option></select></div>
      <div v-if="mode==='layout'"><label :for="uid+'-query'">检查哪个输入位置</label><select :id="uid+'-query'" v-model="query"><option v-for="(token,i) in layout.inputs" :key="i" :value="i">{{i}} · {{tokenName(token)}} · {{i<layout.sourceLength?'A':'B'}}</option></select></div>
      <template v-else>
        <div><label :for="uid+'-mask'">可见关系</label><select :id="uid+'-mask'" v-model="wrong"><option value="correct">按论文规则：A只读A</option><option value="wrong">错误对照：A也读B</option></select></div>
        <div><label :for="uid+'-layers'">传播层数</label><select :id="uid+'-layers'" v-model="layers"><option :value="1">1层</option><option :value="2">2层</option></select></div>
      </template>
    </div>
    <template v-if="mode==='layout'">
      <p class="glm-condition" data-value="shape">A有{{layout.sourceLength}}个输入；B有{{layout.targetCount}}个监督位置；合计{{layout.inputLength}}个输入。</p>
      <div class="glm-scroll" tabindex="0" role="region" aria-label="输入、标签和两维位置表，可横向滚动">
        <table class="glm-layout"><caption>零起算物理下标；A的标签不计入损失</caption><thead><tr><th scope="col">位置</th><th scope="col">输入</th><th scope="col">目标</th><th scope="col">P1</th><th scope="col">P2</th><th scope="col">损失</th></tr></thead><tbody>
          <tr v-for="(token,i) in layout.inputs" :key="i" :class="{'glm-selected':i===Number(query),'glm-part-b':i===layout.sourceLength}" :data-row="i"><th scope="row">{{i}} · {{i<layout.sourceLength?'A':'B'}}</th><td>{{tokenName(token)}}</td><td>{{layout.lossMask[i]?tokenName(layout.targets[i]):'忽略'}}</td><td>{{layout.position1[i]}}</td><td>{{layout.position2[i]}}</td><td>{{layout.lossMask[i]}}</td></tr>
        </tbody></table>
      </div>
      <div class="glm-result" aria-live="polite"><span>当前输入 {{query}} · {{tokenName(layout.inputs[query])}}</span><strong data-value="visible">可读取 {{keys.join('、')}}</strong><p data-value="target">{{layout.lossMask[query]?'此处预测：'+tokenName(layout.targets[query]):'属于A：只提供上下文，不计算目标损失。'}}</p></div>
      <p class="glm-note">“空”是&lt;mask&gt;，“开始”是&lt;sop&gt;，“结束”是&lt;eop&gt;。P1指回A中空的位置；P2从开始符的1起算。位置5的输入是开始符，预测的是片段首词，因此能读自身并不等于看到答案。</p>
    </template>
    <template v-else>
      <div class="glm-result" aria-live="polite"><span>位置{{flow.query}}在第{{layers}}层的值</span><strong class="glm-number" data-value="signal">{{flow.value.text}}</strong><p data-value="path">{{signalPath?'一条信息路径：'+signalPath:'在当前层数内，未来位置6没有通往位置5的路径。'}}</p></div>
      <p class="glm-condition" data-value="edges">共{{flow.edges}}条可见边。位置5直接能读{{flow.directVisible.join('、')}}，其中始终没有6。</p>
      <div class="glm-scroll" tabindex="0" role="region" aria-label="可见关系矩阵，可横向滚动"><table class="glm-matrix"><caption>行是读取者，列是被读取位置；●允许，×禁止</caption><thead><tr><th scope="col">行↓ 列→</th><th v-for="(_,j) in layout.inputs" :key="j" scope="col">{{j}}</th></tr></thead><tbody><tr v-for="(row,i) in flow.mask" :key="i" :class="{'glm-selected':i===flow.query,'glm-part-b':i===layout.sourceLength}"><th scope="row">{{i}} · {{i<layout.sourceLength?'A':'B'}}</th><td v-for="(allow,j) in row" :key="j" :class="{'glm-allowed':allow}" :data-cell="`${i}-${j}`"><span :aria-label="`${i}读取${j}：${allow?'允许':'禁止'}`">{{allow?'●':'×'}}</span></td></tr></tbody></table></div>
      <p data-value="averaging">第一层：A中每个位置得到{{flow.one[0].text}}，当前B位置5得到{{flow.one[flow.query].text}}。第二层：位置5平均读取这5个A值和自己的第一层值，得到{{flow.two[flow.query].text}}。</p>
      <p class="glm-note">错误对照只改变A行，B行保持原样。两层出现非零值证明这条结构允许间接泄漏；没有据此声称真实模型一定学到或使用了这条路径。上方顺序控件只影响本面板。</p>
    </template>
    <footer><span>先预测，再改变一项条件</span><button type="button" @click="reset">复位本例</button></footer>
  </section>
</template>

<style scoped>
.glm-infilling-lab{--glm-accent:#24615c;--glm-ochre:#92601d;margin:32px 0;padding:26px;min-width:0;border:1px solid var(--vp-c-divider);border-top:4px solid var(--glm-accent);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
.glm-infilling-lab header,.glm-infilling-lab footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--vp-c-text-2)}.glm-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--glm-accent)}.glm-infilling-lab h3{font-size:23px;line-height:1.55;margin:14px 0 18px}.glm-infilling-lab p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.glm-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:22px 0}.glm-controls>div{min-width:0}.glm-infilling-lab label{display:block;font-size:13px;font-weight:600}.glm-infilling-lab select{display:block;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit;font-size:13px}.glm-condition{border-left:3px solid var(--glm-ochre);padding-left:12px}.glm-scroll{max-width:100%;overflow:auto;margin:22px 0}.glm-infilling-lab table{display:table;width:100%;margin:0;border-collapse:collapse;white-space:nowrap;font-size:calc(var(--ev-table-unit) * 12);line-height:1.8}.glm-infilling-lab caption{text-align:left;font-size:calc(var(--ev-table-unit) * 12);color:var(--vp-c-text-2);padding:0 0 12px;white-space:normal}.glm-infilling-lab :is(th,td){min-width:0;padding:8px;text-align:center;border:1px solid var(--vp-c-divider)}.glm-infilling-lab th{font-weight:600}.glm-infilling-lab tr{background:var(--vp-c-bg)}.glm-infilling-lab tr:nth-child(2n){background:var(--vp-c-bg)}.glm-infilling-lab .glm-selected{outline:2px solid var(--glm-ochre);outline-offset:-2px}.glm-part-b>*{border-top:3px solid var(--glm-accent)!important}.glm-infilling-lab .glm-matrix{min-width:405px;font-family:var(--vp-font-family-mono)}.glm-infilling-lab .glm-matrix td{color:var(--vp-c-text-3);padding:7px 5px}.glm-infilling-lab .glm-matrix .glm-allowed{background:color-mix(in srgb,var(--glm-accent) 12%,var(--vp-c-bg));color:var(--glm-accent)}.glm-result{display:grid;gap:7px;margin:24px 0}.glm-result>span{font-size:calc(var(--ev-table-unit) * 12);color:var(--vp-c-text-2)}.glm-result>strong{font:600 17px/1.8 var(--vp-font-family-mono);color:var(--glm-accent);overflow-wrap:anywhere}.glm-result .glm-number{font-size:34px}.glm-result p{margin:0}.glm-infilling-lab .glm-note{font-size:12px;color:var(--vp-c-text-2)}.glm-infilling-lab footer{margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}.glm-infilling-lab button{min-height:44px;padding:10px 14px;border:1px solid var(--glm-accent);border-radius:3px;background:var(--vp-c-bg);color:var(--glm-accent);font:600 13px var(--vp-font-family-base);cursor:pointer}.glm-infilling-lab :is(button,select,.glm-scroll):focus-visible{outline:3px solid var(--glm-accent);outline-offset:3px}
:global(.dark .glm-infilling-lab){--glm-accent:#8bcfc0;--glm-ochre:#e5b16c}
@media(max-width:640px){.glm-infilling-lab{padding:18px 14px}.glm-infilling-lab h3{font-size:20px}.glm-controls{grid-template-columns:1fr}.glm-infilling-lab :is(th,td){padding:7px 5px}}
</style>
