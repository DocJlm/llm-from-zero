<script setup>
import { computed, reactive, ref, useId } from 'vue'
import { cameraPoint } from '../utils/seed-spatial.mjs'
const uid=useId(),defaults={u:2,v:1,fx:2,fy:2,cx:0,cy:0,depth:2,yaw:0,tx:0,ty:0,tz:0,convention:'c2w'}
const values=reactive({...defaults}),wrong=ref(false),result=computed(()=>cameraPoint(values))
const basic=[['u','像素横坐标 u',0,6,.25],['v','像素纵坐标 v',0,4,.25],['depth','Z 深度',.5,5,.5],['fx','水平焦距 fx',1,5,.25],['fy','垂直焦距 fy',1,5,.25]]
const advanced=[['cx','主点横坐标 cx',0,3,.25],['cy','主点纵坐标 cy',0,2,.25],['yaw','绕竖直轴旋转（度）',-90,90,15],['tx','相机世界位置 x',-3,3,.5],['ty','相机世界位置 y',-3,3,.5],['tz','相机世界位置 z',-3,3,.5]]
const fmt=n=>Math.abs(n)<.00005?'0':n.toFixed(3).replace(/0+$/,'').replace(/\.$/,'')
const vec=p=>p.map(fmt).join('，')
const triangle=computed(()=>{const scale=170/Math.max(result.value.radial,values.depth,1);return {x:42+result.value.radial*scale,y:222-values.depth*scale}})
function reset(){Object.assign(values,defaults);wrong.value=false}
</script>
<template>
  <section class="seed-spatial-lab" data-spatial-camera :aria-labelledby="uid+'-title'">
    <header>01 / 从像素找到空间点<span>原创相机算例；长度为示意单位，没有模型预测</span></header>
    <h3 :id="uid+'-title'">深度是 2，为什么距离是 3</h3>
    <div class="ss-controls"><label v-for="[key,label,min,max,step] in basic" :key="key" :for="uid+'-'+key">{{label}}：<output>{{values[key]}}</output><input :id="uid+'-'+key" v-model.number="values[key]" :data-camera-input="key" type="range" :min="min" :max="max" :step="step" /></label></div>
    <details data-camera-advanced><summary>移动主点与相机</summary><div class="ss-controls"><label v-for="[key,label,min,max,step] in advanced" :key="key" :for="uid+'-'+key">{{label}}：<output>{{values[key]}}</output><input :id="uid+'-'+key" v-model.number="values[key]" :data-camera-input="key" type="range" :min="min" :max="max" :step="step" /></label></div></details>
    <div class="ss-figures">
      <figure><svg viewBox="0 0 300 260" role="img" :aria-label="`像素位于(${values.u},${values.v})，主点位于(${values.cx},${values.cy})`"><path v-for="i in 7" :key="'x'+i" :d="`M ${30+(i-1)*40} 30 V 230`" stroke="var(--vp-c-divider)" /><path v-for="i in 5" :key="'y'+i" :d="`M 30 ${30+(i-1)*50} H 270`" stroke="var(--vp-c-divider)" /><line :x1="30+values.cx*40" :y1="30+values.cy*50" :x2="30+values.u*40" :y2="30+values.v*50" stroke="var(--ss-ink)" stroke-width="3" /><rect :x="25+values.cx*40" :y="25+values.cy*50" width="10" height="10" fill="var(--ss-orange)" /><circle :cx="30+values.u*40" :cy="30+values.v*50" r="6" fill="var(--ss-ink)" /></svg><figcaption><span class="ss-dot">● 像素</span>与<span class="ss-pred">■ 主点</span>。u向右、v向下；这是一张6×4坐标示意图。</figcaption></figure>
      <figure><svg viewBox="0 0 300 260" role="img" :aria-label="`径向截面：沿光轴${fmt(values.depth)}，离光轴${fmt(result.radial)}，斜距${fmt(result.range)}`"><path d="M 42 30 V 222 H 270" fill="none" stroke="var(--ss-edge)" stroke-width="2" /><path :d="`M 42 222 H ${triangle.x} V ${triangle.y} Z`" fill="var(--ss-wash)" stroke="var(--ss-ink)" stroke-width="3" /><path :d="`M 42 ${triangle.y} H ${triangle.x}`" stroke="var(--ss-orange)" stroke-dasharray="5 4" stroke-width="2" /><circle :cx="triangle.x" :cy="triangle.y" r="6" fill="var(--ss-ink)" /></svg><figcaption>径向截面：竖边是Z深度，横边是离光轴距离 √(x²+y²)，斜边才是到相机的距离。</figcaption></figure>
    </div>
    <div class="ss-cards" role="status" aria-live="polite"><div class="ss-card"><span>相机坐标 (x, y, z)</span><b data-camera-local>{{vec(result.camera)}}</b><small>未单位化射线×Z深度</small></div><div class="ss-card"><span>到相机的距离</span><b data-camera-range>{{fmt(result.range)}}</b><small>Z深度仍是{{values.depth}}</small></div><div class="ss-card"><span>世界坐标</span><b data-camera-world>{{vec(result.world)}}</b><small>改变矩阵显示方向不会改变此点</small></div></div>
    <label class="ss-check"><input v-model="wrong" data-camera-wrong type="checkbox" />比较“先单位化射线，再乘Z”的错误用法</label>
    <p v-if="wrong" class="ss-warning" data-camera-error>错误相机点为({{vec(result.wrongCamera)}})，它离相机恰好{{values.depth}}，却把原来的Z深度改小了；与正确点相差{{fmt(result.wrongPointDistance)}}。位于光轴上时两者才重合。</p>
    <div class="ss-controls"><label :for="uid+'-convention'">矩阵显示方向<select :id="uid+'-convention'" v-model="values.convention" data-camera-convention><option value="c2w">相机 → 世界（c2w）</option><option value="w2c">世界 → 相机（w2c）</option></select></label></div>
    <div class="ss-scroll" role="region" aria-label="相机变换矩阵，窄屏可横向滚动" tabindex="0"><table><caption>{{values.convention==='c2w'?'直接乘相机点得到世界点':'先求此矩阵的逆，再乘相机点'}}；列为x、y、z、常数1</caption><tbody><tr v-for="(row,i) in result.matrix" :key="i"><th scope="row">第{{i+1}}行</th><td v-for="(n,j) in row" :key="j">{{fmt(n)}}</td></tr></tbody></table></div>
    <p class="ss-note">射线为({{vec(result.ray)}})。世界点转回相机再投影，得到像素({{vec(result.roundtrip)}})。移动相机只改变世界坐标；焦距和主点改变像素对应的射线。</p>
    <button type="button" data-camera-reset @click="reset">恢复深度2、距离3</button>
  </section>
</template>
<style scoped src="./seed-spatial-lab.css"></style>
