(() => ({
  url:location.href, scrollY:window.scrollY,
  active:{tag:document.activeElement?.tagName, text:document.activeElement?.textContent?.slice(0,60)},
  answers:[...document.querySelectorAll('.vp-doc details')].map((e,i)=>({
    index:i,open:e.open,height:e.getBoundingClientRect().height,
    summaryTop:e.querySelector('summary').getBoundingClientRect().top,
  })),
  copies:[...document.querySelectorAll('.vp-doc div.language-json button.copy')].map((e,i)=>({
    index:i,className:e.className,top:e.getBoundingClientRect().top,
  })),
}))()
