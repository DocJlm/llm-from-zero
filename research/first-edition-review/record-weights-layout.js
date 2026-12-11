async page=>{
  const {base,ids,css}=__CONFIG__
  await page.setViewportSize({width:320,height:900})
  await page.goto(base+'labs/practice-audit')
  await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
  const out=await page.evaluate(async ({base,ids,css})=>{
    const original=document.querySelector("main .vp-doc h1").parentNode
    const lab=document.createElement('div')
    original.replaceChildren(lab)
    const setting=document.documentElement.style
    const change=document.createElement('style')
    document.head.append(change)
    const records=[]
    const read=async slug=>{
      const response=await fetch(base+slug)
      if(!response.ok)throw Error(slug+' '+response.status)
      const body=await response.text()
      const main=body.split('<main ')[1].split('</main>')[0]
      const stack=[]
      let start=0,depth=0
      for(const match of main.matchAll(/<\/?details\b[^>]*>/g)){
        if(!match[0].startsWith('</')){
          if(depth++===0)start=match.index
        }else if(--depth===0)stack.push(main.slice(start,match.index+match[0].length))
      }
      if(depth!==0)throw Error(slug)
      const wrapper=document.createElement("div")
      const template=document.createElement('template')
      template.innerHTML=stack.join('\n')
      for(const n of template.content.querySelectorAll('script,style,link,iframe'))n.remove()
      for(const n of template.content.querySelectorAll('[src],[srcset]')){
        n.removeAttribute('src')
        n.removeAttribute('srcset')
      }
      wrapper.append(template.content)
      const list=Array.from(wrapper.querySelectorAll('details'))
      for(const d of list)d.open=true
      return {slug,wrapper,list}
    }
    const tally=()=>({count:0,bad:[],largest:0})
    const totals=css?[tally(),tally()]:[tally()]
    for(let i=0;i<ids.length;i+=5){
      const pages=await Promise.all(ids.slice(i,i+5).map(read))
      lab.replaceChildren(...pages.map(p=>p.wrapper))
      setting.setProperty('--ev-doc-font-size','22px')
      void lab.offsetHeight
      await document.fonts.ready
      for(const [idx,stat] of totals.entries()){
        change.textContent=idx?css:''
        for(const {slug,list} of pages){
          if(idx===0)records.push([slug,list.length])
          for(const [j,d] of list.entries()){
            if(!d.clientWidth)throw Error('Hidden '+slug)
            const diff=d.scrollWidth-d.clientWidth
            stat.count++
            stat.largest=Math.max(stat.largest,diff)
            if(diff>1){
              const bad=Array.from(d.querySelectorAll("p,li,summary,td,pre,div"))
                .filter(p=>p.clientWidth>0&&p.scrollWidth-p.clientWidth>1&&getComputedStyle(p).overflowX==='visible')
              stat.bad.push([slug,j,diff,bad.map(e=>e.tagName).slice(0,4).join(','),bad.some(p=>p.querySelector('.katex'))])
            }
          }
        }
      }
      change.textContent=''
    }
    return {view:innerWidth,content:lab.clientWidth,rows:records,totals}
  },{base,ids,css})
  return out
}
