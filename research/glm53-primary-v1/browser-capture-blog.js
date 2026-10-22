async page => {
 await page.waitForSelector('h1')
 return await page.evaluate(()=>({url:location.href,title:document.title,
  text:document.body.innerText,
  images:[...document.images].map((i,n)=>({index:n,src:i.currentSrc||i.src,alt:i.alt,naturalWidth:i.naturalWidth,naturalHeight:i.naturalHeight,width:i.width,height:i.height})),
  links:[...document.querySelectorAll('a[href]')].map(a=>({text:a.innerText,url:a.href})),
  headings:[...document.querySelectorAll('h1,h2,h3,h4')].map(h=>({level:h.tagName,text:h.innerText}))}))
}
