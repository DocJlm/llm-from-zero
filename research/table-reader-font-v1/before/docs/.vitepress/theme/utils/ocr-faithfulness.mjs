// Original teaching fixtures; no OCR model or remote service runs in these widgets.
import { GLYPHS } from './faithful-glyphs.mjs'
export const BASE_CELLS = [['BETA','07'],['ALFA','01'],['GAMA','12'],['NOVA','34'],['RIVA','55'],['SORA','99']]
export const MUTATIONS = {letter:'改一个字母',digit:'改数量的个位',swap:'与右邻格换位',repeat:'复制右邻格',blank:'擦空这一格',occluded:'遮住这一格',normal:'保持原卡片',empty:'整卡无字'}
export const RESPONSES = {original:'沿用原卡片答案',copy:'照着当前图片写',swap:'把两格答案放反',bag:'只列出所有文字',dedup:'删去重复内容',empty:'完全不输出'}
const copy = a => a.map(row=>[...row])
const ensure = (test,message) => {if(!test)throw new Error(message)}
export const cellText = cell => cell===null?'—':cell[0]===null?'_':cell[0]==='?'?'?':cell.join(' ')
export const readText = cells => cells.map(cellText).join('|')
export function editDistance(a,b){
 let prior=Array.from({length:b.length+1},(_,i)=>i)
 for(let i=0;i<a.length;i++){const now=[i+1];for(let j=0;j<b.length;j++)now.push(Math.min(now[j]+1,prior[j+1]+1,prior[j]+Number(a[i]!==b[j])));prior=now}
 return prior[b.length]
}
export function faithfulCase({mutation='letter',index=0,response='original'}={}){
 ensure(Object.hasOwn(MUTATIONS,mutation)&&Object.hasOwn(RESPONSES,response)&&Number.isInteger(index)&&index>=0&&index<6,'Invalid card controls')
 const truth=copy(BASE_CELLS),next=Math.floor(index/3)*3+(index+1)%3
 if(mutation==='letter')truth[index][0]=truth[index][0][0]+'X'+truth[index][0].slice(2)
 if(mutation==='digit')truth[index][1]=truth[index][1][0]+String((Number(truth[index][1][1])+1)%10)
 if(mutation==='swap')[truth[index],truth[next]]=[truth[next],truth[index]]
 if(mutation==='repeat')truth[index]=[...truth[next]]
 if(mutation==='blank')truth[index]=[null,null]
 if(mutation==='occluded')truth[index]=['?',null]
 if(mutation==='empty')truth.forEach((_,i)=>{truth[i]=[null,null]})
 let prediction=copy(truth),raw=''
 if(response==='original')prediction=copy(BASE_CELLS)
 if(response==='swap')[prediction[index],prediction[next]]=[prediction[next],prediction[index]]
 if(response==='dedup'){
  const seen=new Set();prediction=prediction.map(c=>{if(c[0]===null||c[0]==='?')return c;const key=cellText(c);if(seen.has(key))return [null,null];seen.add(key);return c})
 }
 if(response==='bag'){raw=truth.filter(c=>c[0]!==null&&c[0]!=='?').map(cellText).join(' ');prediction=null}
 else if(response==='empty'){raw='';prediction=null}
 else raw=readText(prediction)
 const expected=readText(truth),distance=editDistance(raw,expected)
 const visible=truth.filter(c=>c[0]!==null&&c[0]!=='?')
 const present=visible.filter(c=>new RegExp('(?:^|[^A-Z0-9])'+cellText(c)+'(?=$|[^A-Z0-9])').test(raw)).length
 const rows=truth.map((cell,i)=>({index:i,row:Math.floor(i/3),col:i%3,truth:cell,predicted:prediction?.[i]??null,correct:prediction!==null&&cell[0]===prediction[i][0]&&cell[1]===prediction[i][1],changed:cell[0]!==BASE_CELLS[i][0]||cell[1]!==BASE_CELLS[i][1]}))
 return {truth,prediction,raw,expected,distance,characterScore:1-distance/Math.max(1,raw.length,expected.length),present,visible:visible.length,correct:rows.filter(r=>r.correct).length,format:prediction!==null,rows}
}
export function cardPixels(cells){
 const points=[]
 cells.forEach(([label,quantity],i)=>{
  if(label===null||label==='?')return
  let x=11+(i%3)*48;const y=12+Math.floor(i/3)*16
  ;[...(label+quantity)].forEach((char,j)=>{GLYPHS[char].forEach((row,dy)=>[...row].forEach((bit,dx)=>{if(bit==='1')points.push([x+dx,y+dy])}));x+=5+(j===3?3:1)})
 })
 return points
}

export const DRAFT_CASES = {
 first:{label:'第一处候选就不同',draft:['X','C','D'],target:['A','B','C','D','E']},
 second:{label:'前1个候选相同',draft:['B','X','D'],target:['A','B','C','D','E']},
 third:{label:'前2个候选相同',draft:['B','C','X'],target:['A','B','C','D','E']},
 all:{label:'3个候选全部相同',draft:['B','C','D'],target:['A','B','C','D','E']},
 unconfirmed:{label:'草稿猜EOS，目标还没结束',draft:['EOS','C','D'],target:['A','B','C','D','E']},
 confirmed:{label:'目标也选中了EOS',draft:['B','EOS','D'],target:['A','B','EOS','—','—']}
}
export const DRAFT_MASK = Array.from({length:4},()=>[1,1,1,1])
export const TARGET_MASK = Array.from({length:4},(_,i)=>Array.from({length:4},(_,j)=>Number(j<=i)))
export function draftRound({scenario='first',pause=99}={}){
 ensure(Object.hasOwn(DRAFT_CASES,scenario)&&[0,1,2,3,4,99].includes(pause),'Invalid draft controls')
 const example=DRAFT_CASES[scenario],block=['A',...example.draft]
 if(pause===0)return {block,target:example.target,verified:0,committed:[],pending:'A',finished:false,paused:true,acceptedCandidates:0,discarded:0,kvAdded:0,uniformSlots:1}
 let accepted=1
 for(let i=1;i<4;i++){if(block[i]!==example.target[i])break;accepted++;if(block[i]==='EOS')break}
 const count=Math.min(accepted,pause),committed=block.slice(0,count),finished=committed.at(-1)==='EOS'
 return {block,target:example.target,verified:4,committed,pending:finished?null:example.target[count],finished,paused:!finished&&pause!==99&&count===pause,acceptedCandidates:Math.max(0,count-1),discarded:4-count,kvAdded:count,uniformSlots:count+Number(!finished)}
}
