<script setup>
import {ref,computed,useId} from 'vue'
import {LATENT_PATHS,IMAGE_SIDES,latentGeometry} from '../utils/image-generation.mjs'
const props=defineProps({initialRoute:{type:String,default:'refiner21'}})
const uid=useId(),route=ref(props.initialRoute),height=ref(2048),width=ref(2048),bytes=ref(2)
const r=computed(()=>latentGeometry({route:route.value,height:height.value,width:width.value,bytes:bytes.value}))
const number=n=>n.toLocaleString('zh-CN')
const steps=computed(()=>route.value==='refiner21' ? [
 {name:'细化VAE原生一帧',shape:`${r.value.latentH} × ${r.value.latentW} × 32`,note:'32通道，先记住这一层'},
 {name:'复制首帧，再合并两帧',shape:`${r.value.latentH} × ${r.value.latentW} × 64`,note:'两帧的通道重排到一起'},
 {name:'条件与待生成状态拼接',shape:`${r.value.latentH} × ${r.value.latentW} × 128`,note:'64通道条件 + 64通道状态'},
 {name:'主干输出，再准备解码',shape:'64 → 两帧32 → 一帧32',note:'反向拆帧，去掉复制的首帧'}
] : [
 {name:'VAE原生表示',shape:`${r.value.latentH} × ${r.value.latentW} × ${r.value.nativeChannels}`,note:`高度和宽度各缩小${LATENT_PATHS[route.value].down}倍`},
 {name:'划分图像patch',shape:`${r.value.tokenH} × ${r.value.tokenW} 个位置`,note:`每块${r.value.patch} × ${r.value.patch}个潜空间位置`},
 {name:'送入投影路径',shape:`每位置 ${r.value.patchScalars} 个原始数`,note:'隐藏特征宽度是后续网络的另一维'}
])
function reset(){route.value=props.initialRoute;height.value=2048;width.value=2048;bytes.value=2}
</script>
<template>
 <section class="branch-lab latent-path" data-image-latent :aria-labelledby="uid+'-title'">
  <header><span>01 / 算清每一维</span><small>固定实现的形状算术 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">32通道，怎样变成128通道输入？</h3>
  <p>先选一条路径，再沿每一步看高度、宽度与通道。VAE原生表示、送入主干的数据和图像位置数，分别计账。</p>
  <div class="branch-controls">
   <label :for="uid+'-route'">采用的路径<select :id="uid+'-route'" v-model="route" data-control="route"><option v-for="(p,key) in LATENT_PATHS" :key="key" :value="key">{{p.label}}</option></select></label>
   <label :for="uid+'-bytes'">每个数假设占用<select :id="uid+'-bytes'" v-model.number="bytes" data-control="bytes"><option :value="1">1字节</option><option :value="2">2字节</option><option :value="4">4字节</option></select></label>
   <label :for="uid+'-height'">假设图像高度<select :id="uid+'-height'" v-model.number="height" data-control="height"><option v-for="n in IMAGE_SIDES" :key="n" :value="n">{{n}} 像素</option></select></label>
   <label :for="uid+'-width'">假设图像宽度<select :id="uid+'-width'" v-model.number="width" data-control="width"><option v-for="n in IMAGE_SIDES" :key="n" :value="n">{{n}} 像素</option></select></label>
  </div>
  <ol class="latent-steps" aria-label="数据经过的形状"><li v-for="(item,i) in steps" :key="i"><span class="step-index">{{i+1}}</span><div><b>{{item.name}}</b><output data-value="stage-shape">{{item.shape}}</output><small>{{item.note}}</small></div></li></ol>
  <div class="latent-count" aria-live="polite">
   <figure><svg :viewBox="`0 0 ${r.tokenW} ${r.tokenH}`" role="img" :aria-label="`${r.tokenW}列、${r.tokenH}行，共${r.tokens}个图像位置`"><rect width="100%" height="100%" fill="currentColor" opacity=".06"/><path v-for="n in r.tokenW+1" :key="'x'+n" :d="`M ${n-1} 0 V ${r.tokenH}`"/><path v-for="n in r.tokenH+1" :key="'y'+n" :d="`M 0 ${n-1} H ${r.tokenW}`"/></svg><figcaption>只画图像patch网格，不含文字和条件前缀。</figcaption></figure>
   <dl><div><dt>图像位置数</dt><dd data-value="tokens">{{number(r.tokens)}}</dd></div><div><dt>VAE原生通道</dt><dd data-value="native-channels">{{r.nativeChannels}}</dd></div><div><dt>主干输入通道</dt><dd data-value="model-channels">{{r.modelChannels}}</dd></div><div><dt>每patch原始数值</dt><dd data-value="patch-scalars">{{r.patchScalars}}</dd></div></dl>
  </div>
  <div class="branch-metrics" aria-live="polite"><div><span>VAE原生一帧</span><strong data-value="native-bytes">{{number(r.nativeBytes)}} 字节</strong></div><div><span>当前主干图像输入</span><strong data-value="model-bytes">{{number(r.modelBytes)}} 字节</strong></div><div><span>主干输入换算</span><strong data-value="model-mib">{{r.modelMiB.toFixed(3)}} MiB</strong></div></div>
  <p v-if="route==='refiner21'" class="branch-condition">基础模型先解码成8位图片，细化VAE再编码。上面的128来自帧重排及条件拼接；解码前还要回到原生32通道。两套VAE之间没有直接交换latent。</p>
  <p v-else-if="route==='dit'" class="branch-condition">2×2分块保留全部原始数值，只改变位置数与每块宽度。学习方差的配置还输出额外通道，采样使用预测分量；这里算的是输入。</p>
  <p v-else-if="route==='image30'" class="branch-condition">这里只计算当前待生成图。条件图的VAE/ViT、文字和控制位置另计；patch为1也不意味着内部投影是恒等映射。</p>
  <p v-else class="branch-condition">空间缩小32倍，通道仍有64个。比较数据大小时，也要说明每个数占几字节。</p>
  <details><summary>为什么这不是显存峰值？</summary><p>原生标量数是潜空间高×宽×通道；数据字节再乘每数占用。这里不计模型权重、投影后激活、文字/ViT特征、梯度和临时计算。尺寸与字节选项只用于可整除的形状计算，不等于该发布模型支持的全部分辨率或量化格式。</p><p>原图若按RGB8位计，是 <b data-value="rgb-bytes">{{number(r.rgb8Bytes)}} 字节</b>；这是未压缩像素，不能当PNG文件大小。</p></details>
  <div class="branch-actions"><button type="button" @click="reset">恢复这页的起点</button></div>
 </section>
</template>
<style scoped>
.latent-path{--ink:#8b4c16;border-top:3px solid var(--ink)}.dark .latent-path{--ink:#efb67f}.latent-steps{list-style:none!important;padding:0!important;margin:1rem 0!important;display:grid;gap:.5rem}.latent-steps li{display:flex;gap:.7rem;margin:0!important;padding:.75rem;background:var(--vp-c-bg);border-left:2px solid var(--ink);min-width:0}.step-index{font-family:var(--vp-font-family-mono);font-size:1.4rem;color:var(--ink);flex:none}.latent-steps li>div{min-width:0}.latent-steps b,.latent-steps output,.latent-steps small{display:block}.latent-steps b{font-size:.84rem}.latent-steps output{font-family:var(--vp-font-family-mono);font-size:1.05rem;line-height:1.8;overflow-wrap:anywhere}.latent-steps small{font-size:.78rem;color:var(--vp-c-text-2);line-height:1.7}.latent-count{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:1rem;align-items:center;margin:1rem 0}.latent-count figure{margin:0;min-width:0}.latent-count svg{display:block;max-height:180px;width:100%;color:var(--ink);border:1px solid var(--ink)}.latent-count path{fill:none;stroke:currentColor;stroke-width:.5;vector-effect:non-scaling-stroke;opacity:.5}.latent-count figcaption{font-size:.75rem;line-height:1.6;color:var(--vp-c-text-2);margin-top:.4rem}.latent-count dl{margin:0}.latent-count dl>div{display:flex;justify-content:space-between;gap:.7rem;padding:.35rem 0;border-bottom:1px solid var(--vp-c-divider)}.latent-count dt{font-size:.8rem;color:var(--vp-c-text-2)}.latent-count dd{font-family:var(--vp-font-family-mono);font-size:1rem;margin:0}.latent-path details{font-size:.82rem}@media(max-width:500px){.latent-count{grid-template-columns:1fr}.latent-count svg{max-height:135px}.latent-steps output{font-size:.95rem}}
</style>
