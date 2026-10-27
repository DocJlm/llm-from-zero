<script setup>
import {computed,ref,useId} from 'vue'
import facts from '../data/tinystories-facts.json'
import {parameterLedger,normalizedScore,overlapCounts} from '../utils/tinystories-math.mjs'
const props=defineProps({mode:{type:String,default:'parameters'}}), uid=useId()
const names=['1M','3M','8M','28M','33M','1Layer-21M','2Layers-33M']
const choices=names.map(name=>facts.models.find(r=>r.repository===`roneneldan/TinyStories-${name}`))
const selected=ref(0),construction=ref('published'),score=ref(7),low=ref(3),oldHigh=ref(8),newHigh=ref(10)
const candidate=ref('red boat red boat'),reference=ref('red boat'),n=ref(2)
const row=computed(()=>choices[selected.value]),ledger=computed(()=>parameterLedger(row.value,construction.value))
const previous=computed(()=>normalizedScore(score.value,low.value,oldHigh.value)),current=computed(()=>normalizedScore(score.value,low.value,newHigh.value))
const overlap=computed(()=>overlapCounts(candidate.value,reference.value,Number(n.value)))
const format=value=>new Intl.NumberFormat('zh-CN').format(value)
const decimal=value=>value===null?'未定义':value.toFixed(4)
const title=computed(()=>props.mode==='parameters'?'把名称放在一边，逐项数一次':props.mode==='normalization'?'原分不变，端点变了会怎样？':'同一句话，为什么会得到两种重叠率？')
function reset(){selected.value=0;construction.value='published';score.value=7;low.value=3;oldHigh.value=8;newHigh.value=10;candidate.value='red boat red boat';reference.value='red boat';n.value=2}
</script>

<template>
  <section class="tinystories-lab" :data-tinystories-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="ts-kicker">{{mode==='parameters'?'01 / 参数账':mode==='normalization'?'02 / 端点实验':'03 / 重复计数'}}</span><span class="ts-origin">数值练习 · 不运行模型</span></header>
    <h3 :id="uid+'-title'">{{title}}</h3>
    <template v-if="mode==='parameters'">
      <p>选择发布配置，再把词表和位置容量换成教学假设。宽度、层数与结构规则保持当前选择；结果按默认绑定权重计算。</p>
      <div class="ts-controls">
        <label :for="uid+'-model'">发布配置<select :id="uid+'-model'" v-model="selected"><option v-for="(name,i) in names" :key="name" :value="i">TinyStories-{{name}}</option></select></label>
        <label :for="uid+'-construction'">词表与位置条件<select :id="uid+'-construction'" v-model="construction"><option value="published">发布配置：50257 / 2048</option><option value="teaching">教学假设：10000 / 512</option></select></label>
      </div>
      <p class="ts-condition" data-value="condition">{{construction==='published'?'固定发布配置的构造核算':'本书构造的教学条件，不是原论文运行'}} · 宽度{{ledger.width}} / {{ledger.layers}}层 / {{ledger.heads}}头 / 每头{{ledger.headDim}}维</p>
      <div class="ts-total" aria-live="polite"><span>唯一参数元素</span><strong data-value="parameters">{{format(ledger.total)}}</strong><small>绑定的输入/输出矩阵只计一次</small></div>
      <div class="ts-bar" aria-hidden="true"><span v-for="part in ledger.parts" :key="part.id" :class="'ts-'+part.id" :style="{width:100*part.count/ledger.total+'%'}"></span></div>
      <dl class="ts-ledger"><div v-for="part in ledger.parts" :key="part.id"><dt><i :class="'ts-'+part.id" aria-hidden="true"></i>{{part.label}}<small>{{part.formula}}</small></dt><dd>{{format(part.count)}}</dd></div></dl>
      <p class="ts-note">FP32参数元素：{{format(ledger.fp32Bytes)}}字节。按配置计算的布尔注意力遮罩：{{format(ledger.maskBytes)}}字节。它们都不是加载后的峰值内存或文件格式解析结果。</p>
      <details><summary>查看当前配置来源与计算条件</summary><a :href="row.config_url">{{row.repository}} · config.json</a><p class="ts-identity">固定revision：{{row.revision}}</p><p>前馈宽度4d，Q/K/V无bias；输出与前馈有bias，LayerNorm有缩放与偏移，输入与输出权重绑定。未读取权重张量。</p><p v-if="construction==='teaching'">当前只改V和T，没有取得论文中的token选择映射或原训练运行。</p></details>
    </template>
    <template v-else-if="mode==='normalization'">
      <p>这里的分数是原创教学输入。修改比较对象的最大值，看看同一个原分的位置如何变化；不会产生新的模型成绩。</p>
      <div class="ts-controls ts-four">
        <label :for="uid+'-score'">原分s<input :id="uid+'-score'" v-model="score" type="number" step="any" /></label>
        <label :for="uid+'-low'">最小值<input :id="uid+'-low'" v-model="low" type="number" step="any" /></label>
        <label :for="uid+'-old'">原比较集合的最大值<input :id="uid+'-old'" v-model="oldHigh" type="number" step="any" /></label>
        <label :for="uid+'-new'">新比较集合的最大值<input :id="uid+'-new'" v-model="newHigh" type="number" step="any" /></label>
      </div>
      <div class="ts-results" aria-live="polite">
        <div><span>原端点</span><strong data-value="normalized-old">{{decimal(previous.value)}}</strong><small v-if="previous.reason">{{previous.reason}}</small><small v-else>({{score}} − {{low}}) / ({{oldHigh}} − {{low}})</small></div>
        <div><span>新端点</span><strong data-value="normalized-new">{{decimal(current.value)}}</strong><small v-if="current.reason">{{current.reason}}</small><small v-else>({{score}} − {{low}}) / ({{newHigh}} − {{low}})</small></div>
      </div>
      <p v-if="previous.outside||current.outside" class="ts-condition">当前原分落在某组端点之外，所以对应结果会小于0或大于1。检查比较集合是否真的包含这个对象。</p>
      <p class="ts-note">默认原分始终为7，0.8000变成约0.5714只说明端点改变。显示四位小数；这不是正确率，也没有测量模型退步。</p>
    </template>
    <template v-else>
      <p>按大小写敏感的空白分词，不去标点。逐位置检查“参照中是否存在”，与按参照出现次数裁剪匹配，是两种不同的定义。</p>
      <div class="ts-controls"><label :for="uid+'-candidate'">候选文本<textarea :id="uid+'-candidate'" v-model="candidate" rows="2" maxlength="300"></textarea></label><label :for="uid+'-reference'">参照文本<textarea :id="uid+'-reference'" v-model="reference" rows="2" maxlength="300"></textarea></label></div>
      <label class="ts-n" :for="uid+'-n'">相邻词数n<select :id="uid+'-n'" v-model="n"><option v-for="size in [1,2,3,4]" :key="size" :value="size">{{size}}{{size===2?'（二元组）':''}}</option></select></label>
      <div class="ts-results" aria-live="polite"><div><span>逐位置查存在</span><strong data-value="membership">{{overlap.denominator?`${overlap.membership} / ${overlap.denominator}`:'未定义'}}</strong><small>{{decimal(overlap.membershipValue)}}</small></div><div><span>按参照次数裁剪</span><strong data-value="clipped">{{overlap.denominator?`${overlap.clipped} / ${overlap.denominator}`:'未定义'}}</strong><small>{{decimal(overlap.clippedValue)}}</small></div></div>
      <p v-if="!overlap.denominator" class="ts-condition" role="status">候选不足以形成一个{{n}}元组，分母为0；不把缺少可比对象算成满分。</p>
      <ol v-else class="ts-grams" aria-label="候选各位置的匹配"><li v-for="gram in overlap.rows" :key="gram.position"><span class="ts-position">{{gram.position}}</span><code>{{gram.words.join(' · ')}}</code><span>存在：{{gram.member?'是':'否'}}<br />裁剪：{{gram.clipped?'计1次':gram.member?'次数已用尽':'不匹配'}}</span></li></ol>
      <p class="ts-note">参照共有{{overlap.referencePositions}}个ngram位置。当前定义用于本书反例；没有据此认定原论文采用了其中哪一种实现。</p>
    </template>
    <footer><span>改变条件，再解释变化来自哪里</span><button type="button" @click="reset">复位本例</button></footer>
  </section>
</template>

<style scoped>
.tinystories-lab{--ts-accent:#24615c;--ts-ochre:#92601d;--ts-muted:#758784;margin:32px 0;padding:26px;min-width:0;border:1px solid var(--vp-c-divider);border-top:4px solid var(--ts-accent);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
.tinystories-lab header,.tinystories-lab footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}.ts-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--ts-accent)}.ts-origin,.ts-note,.tinystories-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}.tinystories-lab h3{font-size:23px;line-height:1.55;margin:14px 0 18px}.tinystories-lab p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.ts-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:22px 0}.tinystories-lab label{display:block;min-width:0;font-size:13px;font-weight:600}.tinystories-lab :is(select,input,textarea){display:block;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}.tinystories-lab textarea{resize:vertical;font-weight:400;line-height:1.8}.ts-condition{border-left:3px solid var(--ts-ochre);padding-left:12px}.ts-total{display:grid;gap:6px;margin:22px 0}.ts-total>span,.ts-total>small{font-size:12px;color:var(--vp-c-text-2)}.ts-total strong{font:600 clamp(25px,4vw,34px)/1.7 var(--vp-font-family-mono);color:var(--ts-accent);overflow-wrap:anywhere}.ts-bar{display:flex;width:100%;height:12px;margin:24px 0 12px;background:var(--vp-c-divider)}.ts-token{background:var(--ts-accent)}.ts-position{background:var(--ts-ochre)}.ts-blocks{background:var(--ts-muted)}.ts-norm{background:var(--vp-c-text-1)}.ts-ledger{margin:0}.ts-ledger>div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;padding:13px 0;border-bottom:1px solid var(--vp-c-divider);align-items:center}.ts-ledger dt{font-size:13px}.ts-ledger dt i{display:inline-block;width:9px;height:9px;margin-right:8px}.ts-ledger small{display:block;font:11px/1.8 var(--vp-font-family-mono);color:var(--vp-c-text-2);margin:5px 0 0 17px;overflow-wrap:anywhere}.ts-ledger dd{margin:0;font:600 15px/1.8 var(--vp-font-family-mono)}.tinystories-lab details{border-top:1px solid var(--vp-c-divider);margin-top:20px;padding-top:6px}.tinystories-lab summary{min-height:44px;padding:10px 0;font-size:13px;line-height:1.8;cursor:pointer}.tinystories-lab details a{font-size:13px;overflow-wrap:anywhere}.tinystories-lab .ts-identity{font:11px/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere}.ts-results{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;margin:26px 0}.ts-results>div{min-width:0;border-top:2px solid var(--ts-accent);padding-top:14px;display:grid;gap:8px}.ts-results span,.ts-results small{font-size:12px;color:var(--vp-c-text-2);overflow-wrap:anywhere}.ts-results strong{font:600 28px/1.6 var(--vp-font-family-mono);color:var(--ts-accent);overflow-wrap:anywhere}.ts-n{max-width:240px}.tinystories-lab .ts-grams{padding:0;list-style:none;margin:22px 0;max-height:340px;overflow:auto}.ts-grams li{display:grid;grid-template-columns:28px minmax(0,1fr) 100px;gap:12px;align-items:center;border-top:1px solid var(--vp-c-divider);padding:12px 0;font-size:12px}.ts-grams .ts-position{background:none;color:var(--vp-c-text-2);font-family:var(--vp-font-family-mono)}.ts-grams code{white-space:normal;overflow-wrap:anywhere;font-size:12px}.ts-grams li>span:last-child{color:var(--vp-c-text-2);line-height:1.9}.tinystories-lab footer{margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}.tinystories-lab button{min-height:44px;padding:10px 14px;border:1px solid var(--ts-accent);border-radius:3px;background:var(--vp-c-bg);color:var(--ts-accent);font:600 13px var(--vp-font-family-base);cursor:pointer}.tinystories-lab :is(button,select,input,textarea,summary):focus-visible{outline:3px solid var(--ts-accent);outline-offset:3px}
:global(.dark .tinystories-lab){--ts-accent:#8bcfc0;--ts-ochre:#e5b16c;--ts-muted:#a1b3b0}
@media(max-width:640px){.tinystories-lab{padding:18px 14px}.tinystories-lab h3{font-size:20px}.ts-controls,.ts-results{grid-template-columns:1fr}.ts-results strong{font-size:25px}.ts-ledger dd{font-size:14px}.ts-grams li{grid-template-columns:24px minmax(0,1fr);gap:6px 8px}.ts-grams li>span:last-child{grid-column:2}.ts-n{max-width:none}}
</style>
