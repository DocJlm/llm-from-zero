// Extends Lab96's capability client and immutable request-ID conventions.
export {makeId,reviewLabels} from './legacy-client'
export function client(getToken){
  return async function request(path,body,blob=false){
    if(!path.startsWith('/api/'))throw new Error('无效的本地请求')
    const token=getToken(),response=await fetch(path,{method:body===undefined?'GET':'POST',headers:{Authorization:`Bearer ${token}`,...(body===undefined?{}:{'Content-Type':'application/json; charset=utf-8'})},body:body===undefined?undefined:JSON.stringify(body),cache:'no-store',redirect:'error',credentials:'omit'})
    const value=response.ok&&blob?await response.blob():await response.json()
    if(token!==getToken())throw Object.assign(new Error('连接已变化'),{code:'connection_changed'})
    if(!response.ok)throw Object.assign(new Error(value.message||'请求未完成'),{code:value.error_code})
    return value
  }
}
export const query=(path,data)=>path+'?'+new URLSearchParams(Object.entries(data).filter(([,v])=>v!==null&&v!==undefined)).toString()
export async function filePayload(file){
  if(file.size>20*1024*1024)throw new Error('单个文件不能超过20 MiB。')
  const bytes=await file.arrayBuffer(),digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('')
  const encoded=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onerror=()=>reject(new Error('文件读取失败'));reader.onload=()=>resolve(String(reader.result).split(',')[1]);reader.readAsDataURL(new Blob([bytes]))})
  return {asset_id:'A'+crypto.randomUUID().replaceAll('-','').slice(0,20),kind:file.name.toLowerCase().endsWith('.png')?'image':'audio',body_base64:encoded,sha256:digest,provenance:file.name+' · 读者上传原件'}
}
