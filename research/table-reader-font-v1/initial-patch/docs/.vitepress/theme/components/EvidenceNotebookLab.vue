<script setup>
import {computed,reactive,ref,useId,watch} from 'vue'
import {geometryExample,sampleExample,citationCases,citationExample,initialNoteState,noteAction,noteProjection,receiptExample,denominatorExample} from '../utils/evidence-notebook.mjs'
import saved from '../data/evidence-notebook-examples.json'

const props=defineProps({mode:{type:String,default:'geometry'}}),uid=useId()
const headings={geometry:['01 / 坐标','框在图块里，依据在原页上'],clock:['02 / 时间','一小段时间，究竟含几个样本'],citation:['03 / 支持','找到了数字，回答的却是哪一列'],version:['04 / 历史','新审核会不会改写旧笔记'],receipt:['05 / 回执','没看到提示，是否已经保存'],denominator:['06 / 分母','没有回答的问题，去了哪里']}
const mode=computed(()=>headings[props.mode]?props.mode:'geometry')
const geometry=reactive({left:'251',top:'251',right:'751',bottom:'751',units:'per1000'}),clock=reactive({start:'0.10001',end:'0.10007'})
const citation=ref('wrong_column'),reveal=ref(false),state=ref(initialNoteState()),selected=ref(1)
const receipt=reactive({phase:'after_commit',retry:'same'}),counts=reactive({total:12,answered:9,located:8,supported:6})
const result=computed(()=>({geometry:()=>geometryExample(geometry),clock:()=>sampleExample(clock),citation:()=>citationExample(citation.value),version:()=>noteProjection(state.value),receipt:()=>receiptExample(receipt),denominator:()=>denominatorExample(counts)})[mode.value]())
const selectedNote=computed(()=>result.value.notes?.find(n=>n.revision===selected.value))
const words={current:'当前资料',historical:'历史资料',redacted:'已隐藏',unreviewed:'语义待审',supported:'支持',unsupported:'不支持',unknown:'无法判断',not_evaluated:'先修机械错误'}
const errors={invalid_decimal:'请填写普通十进制数，最多9位小数。',integer_box_required:'图像选择器的四条边需要整数。',empty_box:'右边应大于左边，下边应大于上边。',outside_view:'选框越出了视图边界。',padding_selected:'选框碰到了补边；这部分没有原图依据。',empty_interval:'结束时间应大于开始时间。',outside_clip:'请在这段1秒片段内选择。',empty_sample_selection:'区间内没有本采样网格的时间点，不能生成空证据。',invalid_count:'请填写0到100之间的整数。',inconsistent_counts:'应满足：已确认支持 ≤ 能定位 ≤ 有回答 ≤ 全部问题。'}
const span=(x)=>'['+x.join(', ')+')'
const percent=x=>x.value===null?'未定义':(x.value*100).toFixed(2)+'%'
const fraction=x=>x.numerator+' / '+x.denominator
const rect=x=>({x:x[0],y:x[1],width:x[2]-x[0],height:x[3]-x[1]})
const sampleX=n=>35+n/32000*530
const record=computed(()=>JSON.stringify({kind:'author-defined teaching example',mode:mode.value,input:mode.value==='geometry'?geometry:mode.value==='clock'?clock:mode.value==='citation'?{case:citation.value}:mode.value==='version'?{head:state.value.head,allowed:state.value.allowed}:mode.value==='receipt'?receipt:counts,result:mode.value==='citation'&&!reveal.value?{mechanical:result.value.mechanical,checker_semantic_status:result.value.checker_semantic_status}:result.value,sources:saved.sources},null,2))
watch(citation,()=>{reveal.value=false})
function act(action){const before=state.value.notes.length;state.value=noteAction(state.value,action);if(action==='save'&&state.value.notes.length>before)selected.value=state.value.notes.length}
function reset(){
  Object.assign(geometry,{left:'251',top:'251',right:'751',bottom:'751',units:'per1000'});Object.assign(clock,{start:'0.10001',end:'0.10007'});citation.value='wrong_column';reveal.value=false;state.value=initialNoteState();selected.value=1;Object.assign(receipt,{phase:'after_commit',retry:'same'});Object.assign(counts,{total:12,answered:9,located:8,supported:6})
}
const outcomeNames={original_receipt:'返回原保存回执，没有新写入',committed:'这次请求已提交',operation_conflict:'操作ID冲突：已登记请求的内容不能改变',note_revision_conflict:'笔记版本冲突：预期0，库中已是1'}
</script>

<template>
  <section class="en-lab" :data-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="eyebrow">{{headings[mode][0]}}</span><span class="scope">交互算例 · 无模型调用</span></header>
    <h3 :id="uid+'-title'">{{headings[mode][1]}}</h3>
    <template v-if="mode==='geometry'">
      <p>从600×900原页裁下[100,200,500,800]，缩成200×300，再在左/上/右/下补10/20/30/40像素。视图是240×360，灰色补边没有原页内容。</p>
      <div class="controls"><label :for="uid+'-units'">输入单位<select :id="uid+'-units'" v-model="geometry.units"><option value="per1000">千分坐标（相对整个含补边视图）</option><option value="pixel">视图像素边界</option></select></label></div>
      <div class="controls four"><label v-for="(name,key) in {left:'左边',top:'上边',right:'右边',bottom:'下边'}" :key="key" :for="uid+'-'+key">{{name}}<input :id="uid+'-'+key" v-model="geometry[key]" type="number" min="0" step="1"></label></div>
      <div class="geometry-pair">
        <figure><figcaption>当前视图 · 240 × 360</figcaption><svg viewBox="-8 -8 256 376" role="img" aria-label="含补边的局部视图与所选框"><rect x="0" y="0" width="240" height="360" class="pad"/><rect x="10" y="20" width="200" height="300" class="crop"/><path d="M10 120H210M10 220H210M110 20V320" class="grid"/><text x="45" y="77">局部内容</text><rect v-if="result.ok" v-bind="rect(result.view_box)" class="selection"/></svg></figure>
        <figure><figcaption>原页坐标 · 600 × 900</figcaption><svg viewBox="-10 -10 620 920" role="img" aria-label="原页中的裁剪范围及逆映射选框"><rect x="0" y="0" width="600" height="900" class="paper"/><rect x="100" y="200" width="400" height="600" class="crop"/><path d="M100 400H500M100 600H500M300 200V800" class="grid"/><text x="120" y="160" class="large-svg-text">被裁出的范围</text><rect v-if="result.ok" v-bind="rect(result.source_box)" class="selection"/></svg></figure>
      </div>
      <div v-if="result.ok" class="result" aria-live="polite"><p>连续原页边界：<strong>{{result.source_fractions.join('，')}}</strong></p><p>覆盖的整数像素框：<strong>{{result.pixel_cover.join('，')}}</strong></p><p>先去补边，再还原缩放，最后加裁剪起点。几何可逆不等于恢复被缩小丢掉的内容。</p></div>
      <p v-else class="notice" role="status">{{errors[result.error]||result.error}}</p>
    </template>

    <template v-else-if="mode==='clock'">
      <p>原声音16kHz，从第8000帧切出16000帧，局部第0秒位于原录音第0.5秒。这里选取时间点落在半开区间内的样本，不播放声音。</p>
      <div class="controls"><label :for="uid+'-start'">片段起点（秒）<input :id="uid+'-start'" v-model="clock.start" inputmode="decimal"></label><label :for="uid+'-end'">片段终点（秒，不含）<input :id="uid+'-end'" v-model="clock.end" inputmode="decimal"></label></div>
      <div class="buttons"><button type="button" @click="Object.assign(clock,{start:'0.10001',end:'0.10007'})">只取一个样本</button><button type="button" @click="Object.assign(clock,{start:'0.10001',end:'0.10005'})">试一个空区间</button><button type="button" @click="Object.assign(clock,{start:'0.1',end:'0.2'})">查看较长片段</button></div>
      <svg class="timeline" viewBox="0 0 600 135" role="img" aria-label="原样本时钟与切片位置"><path d="M35 80H565" class="axis"/><rect x="167.5" y="45" width="265" height="35" class="crop"/><text x="170" y="30">片段 [8000,24000)</text><text x="30" y="110">0</text><text x="520" y="110">32000</text><template v-if="result.ok"><line :x1="sampleX(result.source_frames[0])" y1="40" :x2="sampleX(result.source_frames[0])" y2="85" class="sample-mark"/><line :x1="sampleX(result.source_frames[1])" y1="45" :x2="sampleX(result.source_frames[1])" y2="80" class="sample-mark"/></template></svg>
      <div v-if="result.ok" class="result" aria-live="polite"><p>秒数 × 16000：{{span(result.products)}}；两端向上取整得到片段帧 <strong>{{span(result.view_frames)}}</strong>。</p><p>加8000后：原件帧 <strong>{{span(result.source_frames)}}</strong>，共{{result.samples}}个样本。</p><p>原件样本时间：{{span(result.source_seconds)}} 秒。图上的线只作位置示意，精确边界以分数和样本编号为准。</p></div>
      <p v-else class="notice" role="status">{{errors[result.error]||result.error}}</p>
    </template>

    <template v-else-if="mode==='citation'">
      <label :for="uid+'-case'">选择一条作者例子<select :id="uid+'-case'" v-model="citation"><option v-for="(c,key) in citationCases" :value="key" :key="key">{{c.label}}</option></select></label>
      <div class="example-table" role="group" aria-label="作者表格示意"><table v-if="citation!=='no_context'"><caption>用于比较行列的作者小表</caption><thead><tr><th>ROW</th><th>VALUE</th><th>DETAIL</th></tr></thead><tbody><tr><th>A1</th><td :class="{chosen:citation==='correct'||citation==='duplicate'}">18</td><td :class="{chosen:citation==='wrong_column'}">81</td></tr></tbody></table><p v-else>当前槽位只给出分母讲义中的一个数字，不含表头：<strong class="single-number">6</strong></p></div>
      <p>问题：{{result.question}}</p><blockquote>{{result.claim}}</blockquote>
      <p>本次槽位：{{result.slots.join('、')}}；独立父来源数：{{result.independent_sources}}；引用目标：{{result.target}}。</p>
      <div class="result" aria-live="polite"><p>机械核查：<strong>{{result.mechanical==='passed'?'位置与对应关系通过':result.mechanical}}</strong></p><p v-if="result.mechanical==='passed'">检查器的语义状态仍是<strong>语义待审</strong>。</p></div>
      <button type="button" @click="reveal=!reveal">{{reveal?'收起作者判读':'查看作者判读'}}</button>
      <p v-if="reveal" class="notice">作者参考：{{words[result.semantic]}}。{{result.explanation}} 这不是模型评审结果。</p>
    </template>

    <template v-else-if="mode==='version'">
      <p>这是页面内的有限状态演示。两版原件用v1/v2代称不同摘要；每次保存都记录候选当时的来源与审核。它不会操作你的真实工作库。</p>
      <div class="status-line"><span>当前采用：{{result.head}}</span><span>{{result.allowed?'资料可见':'资料已隐藏'}}</span><span v-if="result.candidate">候选：{{result.candidate.source}} · {{words[result.candidate.review]}}</span></div>
      <div class="buttons"><button type="button" @click="act('save')">保存当前候选</button><button type="button" @click="act('review')">明确审核为支持</button><button type="button" @click="act('replace')">同一资产采用v2</button><button type="button" @click="act('prepare')">用当前版准备新候选</button><button type="button" @click="act(result.allowed?'hide':'restore')">{{result.allowed?'隐藏资料':'恢复资料可见'}}</button></div>
      <p class="notice" role="status">{{result.event}}</p>
      <label v-if="result.notes.length" :for="uid+'-revision'">回看保存修订<select :id="uid+'-revision'" v-model.number="selected"><option v-for="n in result.notes" :key="n.revision" :value="n.revision">修订 {{n.revision}} · {{words[n.visibility]}}</option></select></label>
      <article v-if="selectedNote" class="note-sheet"><h4>修订 {{selectedNote.revision}}</h4><template v-if="selectedNote.visibility!=='redacted'"><p>保存时引用：<strong>{{selectedNote.source}}</strong> · {{words[selectedNote.visibility]}}</p><p>保存时审核：<strong>{{words[selectedNote.review]}}</strong></p></template><p v-else>资料已隐藏，来源内容与审核快照不再展示。</p></article>
      <p v-else class="muted">尚未保存笔记。可以先保存一次，再审核，再保存一次，比较两版。</p>
    </template>

    <template v-else-if="mode==='receipt'">
      <p>假定候选和当前权限已检查通过，只观察事务和回执。浏览器里的“未确认”可以对应两种不同的库内状态。</p>
      <div class="controls"><label :for="uid+'-phase'">中断发生在哪一刻<select :id="uid+'-phase'" v-model="receipt.phase"><option value="before_commit">提交前退出，事务回滚</option><option value="after_commit">已提交，但成功响应丢失</option><option value="confirmed">已提交且浏览器收到成功</option></select></label><label :for="uid+'-retry'">下一次怎么发送<select :id="uid+'-retry'" v-model="receipt.retry"><option value="same">原操作ID、原笔记ID、原请求</option><option value="changed">原操作ID，但改了注释</option><option value="new_operation">新操作ID，原笔记ID，预期仍为0</option><option value="new_note">新操作ID，同时生成新笔记ID</option></select></label></div>
      <div class="two-columns"><div class="note-sheet"><h4>重试前，页面看到</h4><strong>{{result.visible_before}}</strong><p>教学揭示库内实际笔记数：{{result.database_notes_before}}。</p></div><div class="note-sheet"><h4>发送后，服务返回</h4><strong>{{outcomeNames[result.response.outcome]}}</strong><p>库内实际笔记数：{{result.database_notes_after}}。</p></div></div>
      <p v-if="result.database_notes_after===2" class="notice">生成了两个不同的笔记身份，所以出现两份记录。不能把“换一个ID再试”当成通用恢复办法。</p>
      <p v-else-if="receipt.retry==='changed'&&receipt.phase==='before_commit'" class="notice">先前没有登记操作，所以改过的内容这次能够提交；这也说明页面应保留原意图，不能在结果未知时悄悄换内容。</p>
      <p class="formula">请求 {{result.retry_request.operation_id}} / {{result.retry_request.note_id}}，预期修订 {{result.retry_request.expected_revision}}。</p>
    </template>

    <template v-else>
      <p>把全部计划问题留在表里。下面的数字由你设定，只练习计算口径，不代表任何模型的实测成绩。</p>
      <div class="controls four"><label v-for="(label,key) in {total:'全部问题',answered:'有回答',located:'其中能定位',supported:'其中已确认支持'}" :key="key" :for="uid+'-'+key">{{label}}<input :id="uid+'-'+key" v-model="counts[key]" type="number" min="0" max="100" step="1"></label></div>
      <template v-if="result.ok"><div class="rates" aria-live="polite"><article v-for="(label,key) in {answer_coverage:'回答覆盖',location_given_answer:'回答中的定位通过',support_given_answer:'回答中的支持比例',support_all:'全部问题的受支持覆盖'}" :key="key"><small>{{label}}</small><strong>{{fraction(result[key])}}</strong><span>{{percent(result[key])}}</span></article></div><p>没有回答：{{result.missing}}；有回答但定位失败：{{result.location_failed}}；能定位但尚未确认支持：{{result.support_unconfirmed}}。未确认可以包含错误或未审核，不能直接当作已证实的反例。</p><p v-if="!result.total||!result.answered" class="notice">分母为零的比例保持未定义；没有题目或没有回答，都不能自动写成100%。</p></template>
      <p v-else class="notice" role="status">{{errors[result.error]||result.error}}</p>
    </template>
    <footer><span>仅在本页计算，不写入真实笔记</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="raw"><summary>查看当前输入、结果和来源身份</summary><pre tabindex="0">{{record}}</pre></details>
  </section>
</template>

<style scoped>
.en-lab{--ink:#087870;--warm:#a66812;--sheet:var(--vp-c-bg);min-width:0;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:5px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
header,footer{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap}.eyebrow{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.06em;color:var(--ink)}.scope,footer>span,.muted{font-size:12px;color:var(--vp-c-text-2)}.en-lab h3{margin:12px 0 20px;font-size:23px;line-height:1.45}.en-lab h4{margin:0 0 12px;font-size:16px}.en-lab p{font-size:14px;line-height:1.9;margin:16px 0}.en-lab strong{font-weight:650}.controls{display:flex;flex-wrap:wrap;gap:16px;margin:18px 0}.controls>label{flex:1 1 210px;min-width:0}.controls.four>label{flex-basis:105px}label{display:block;font-size:13px;font-weight:600}.en-lab input,.en-lab select{display:block;width:100%;min-height:44px;box-sizing:border-box;margin-top:7px;border:1px solid var(--vp-c-divider);border-radius:3px;padding:9px 10px;background:var(--sheet);color:inherit;font:inherit}.en-lab button{min-height:44px;padding:9px 13px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--sheet);color:var(--ink);font:600 13px/1.4 var(--vp-font-family-base);cursor:pointer}.en-lab button:hover{border-color:var(--ink)}.en-lab :is(input,select,button,summary,pre):focus-visible{outline:3px solid var(--ink);outline-offset:3px}.buttons{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}.geometry-pair,.two-columns{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin:20px 0}.geometry-pair figure{margin:0;min-width:0;display:flex;align-items:center;flex-direction:column}.geometry-pair figcaption{font-size:12px;margin-bottom:12px}.geometry-pair svg{width:100%;max-height:290px;display:block}.pad{fill:#c8cbca}.paper{fill:var(--sheet);stroke:var(--vp-c-divider);stroke-width:2}.crop{fill:#dbece7;stroke:var(--ink);stroke-width:2}.grid{stroke:#9fbab0;stroke-width:1;fill:none}.selection{fill:#e3b64c55;stroke:var(--warm);stroke-width:3;vector-effect:non-scaling-stroke}.geometry-pair text{font-size:15px;fill:#24483e}.geometry-pair .large-svg-text{font-size:28px}.result,.notice{padding:14px 17px;border-left:3px solid var(--ink);background:var(--sheet)}.result p{margin:6px 0}.notice{border-color:var(--warm)}.timeline{display:block;width:100%;max-height:150px;margin:16px 0}.timeline text{font-size:16px;fill:var(--vp-c-text-1)}.axis{stroke:var(--vp-c-text-2);stroke-width:2}.sample-mark{stroke:var(--warm);stroke-width:3}.example-table{overflow-x:auto}.example-table table{display:table;width:100%;table-layout:fixed;margin:16px 0}.example-table caption{font-size:calc(var(--ev-table-unit) * 12);color:var(--vp-c-text-2);text-align:left;padding-bottom:8px}.example-table :is(th,td){text-align:center}.example-table .chosen{background:#e3b64c44;border-bottom:3px solid var(--warm)}.single-number{display:block;font-size:50px;padding:12px 0}.status-line{display:flex;gap:12px;flex-wrap:wrap;font-size:13px;color:var(--ink)}.note-sheet{padding:22px;border:1px solid var(--vp-c-divider);background:var(--sheet);margin:18px 0}.two-columns .note-sheet{margin:0}.formula{font-family:var(--vp-font-family-mono);overflow-wrap:anywhere}.rates{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:20px 0}.rates article{padding:18px;border-top:2px solid var(--ink);background:var(--sheet);display:flex;flex-direction:column;gap:10px}.rates small{font-size:12px}.rates strong{font:600 27px/1.4 var(--vp-font-family-mono)}.rates span{font-size:14px;color:var(--ink)}footer{border-top:1px solid var(--vp-c-divider);padding-top:18px;margin-top:26px}.raw{margin-top:16px}.raw summary{cursor:pointer;font-size:13px;min-height:44px;line-height:44px}.raw pre{max-height:320px;overflow:auto;white-space:pre;font-size:12px;padding:16px;background:var(--sheet)}
@media(max-width:620px){.en-lab{padding:18px 14px}.en-lab h3{font-size:21px}.geometry-pair{gap:12px}.two-columns{grid-template-columns:1fr}.rates{gap:10px}.rates article{padding:12px}.rates strong{font-size:23px}.controls.four>label{flex:1 1 calc(50% - 16px)}.scope{width:100%}}

.dark .en-lab{--ink:#73d2c3;--warm:#e8b35f}.example-table td{background:var(--sheet);color:var(--vp-c-text-1)}.example-table td.chosen{background:#f3e2b7;color:#47350e}.geometry-pair .large-svg-text{fill:var(--vp-c-text-1)}.crop{stroke:#087870}.selection{stroke:#a66812}.sample-mark{stroke:#a66812}
</style>
