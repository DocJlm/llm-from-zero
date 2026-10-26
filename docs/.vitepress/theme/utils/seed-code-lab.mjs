const splits=['train','validation','test'];const modes=['all','style','oracle','hash']
function integer(n,min,max,label){if(!Number.isInteger(n)||n<min||n>max)throw new RangeError(label)}
export function filterPrograms(rows,{threshold=7,mode='style',split='all'}={}){
 integer(threshold,0,10,'threshold');if(!modes.includes(mode)||!(split==='all'||splits.includes(split)))throw new RangeError('condition')
 if(!Array.isArray(rows)||rows.length===0)throw new TypeError('rows')
 for(const r of rows){if(!Array.isArray(r)||r.length!==6)throw new TypeError('row');integer(r[0],0,87,'group');integer(r[1],0,2,'split');integer(r[2],0,3,'style');integer(r[3],0,10,'score');if(typeof r[4]!=='boolean')throw new TypeError('correct');integer(r[5],0,703,'rank')}
 const selected=rows.filter(r=>split==='all'||r[1]===splits.indexOf(split));const limits=[0,1,2].map(s=>rows.filter(r=>r[1]===s&&r[3]>=threshold).length)
 const kept=selected.filter(r=>mode==='all'||(mode==='style'?r[3]>=threshold:mode==='oracle'?r[4]:r[5]<limits[r[1]]))
 const correct=kept.filter(r=>r[4]).length,known=selected.filter(r=>r[4]).length
 return {total:selected.length,kept:kept.length,correct,wrong:kept.length-correct,droppedCorrect:known-correct,ratio:kept.length?correct/kept.length:null,groups:new Set(selected.map(r=>r[0])).size,covered:new Set(kept.filter(r=>r[4]).map(r=>r[0])).size,styles:[0,1,2,3].map(s=>({total:selected.filter(r=>r[2]===s).length,kept:kept.filter(r=>r[2]===s).length,correct:kept.filter(r=>r[2]===s&&r[4]).length}))}
}
export function fimLayout(text,start,end){
 if(typeof text!=='string')throw new TypeError('text');const chars=Array.from(text);integer(start,0,chars.length,'start');integer(end,start,chars.length,'end')
 const prefix=chars.slice(0,start).join(''),middle=chars.slice(start,end).join(''),suffix=chars.slice(end).join('')
 return {length:chars.length,prefix,middle,suffix,prompt:'<[fim-suffix]>'+suffix+'<[fim-prefix]>'+prefix+'<[fim-middle]>'}
}
export function moveFimCut(bounds,which,value,length){
 integer(length,0,100000,'length');integer(bounds.start,0,length,'start');integer(bounds.end,bounds.start,length,'end');integer(value,0,length,'cut')
 if(which==='start')return {start:value,end:Math.max(value,bounds.end)}
 if(which==='end')return {start:Math.min(bounds.start,value),end:value}
 throw new RangeError('cut kind')
}
export function editDistance(a,b){
 const x=Array.from(a),y=Array.from(b);let row=Array.from({length:y.length+1},(_,i)=>i)
 for(let i=0;i<x.length;i++){const next=[i+1];for(let j=0;j<y.length;j++)next.push(Math.min(next[j]+1,row[j+1]+1,row[j]+(x[i]!==y[j]?1:0)));row=next}return row[y.length]
}
export function editState(kind,step){
 integer(step,0,2,'step');const choices={insert:['ab','acb','ab'],replace:['return x + 2','return x + 3','return x + 2']};if(!Object.hasOwn(choices,kind))throw new RangeError('edit kind')
 const states=choices[kind];return {initial:states[0],current:states[step],states:states.slice(0,step+1),operations:step,distance:editDistance(states[0],states[step])}
}
export function diffusionCost({block=32,rounds=4,ms=2}={}){
 if(![16,32,64].includes(block))throw new RangeError('block');integer(rounds,1,12,'rounds');integer(ms,1,8,'ms')
 const blocks=128/block,generation=blocks*rounds*ms,total=generation+8+10
 return {block,blocks,rounds,ms,final:128,predicted:128*rounds,generation,prefill:8,verification:10,total,arTotal:146,speedRatio:146/total,measured:false}
}
