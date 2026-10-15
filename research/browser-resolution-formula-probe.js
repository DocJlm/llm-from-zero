async (page) => {
  const answer=page.locator('.vp-doc details').filter({has:page.locator('summary',{hasText:/^查看解答$/})}).nth(2);
  return await answer.evaluate(el=>({open:el.open,targets:[...el.querySelectorAll('[tabindex],.katex-display')].map(node=>({
    tag:node.tagName,className:node.className,role:node.getAttribute('role'),label:node.getAttribute('aria-label'),tabindex:node.getAttribute('tabindex'),
    width:node.clientWidth,scroll:node.scrollWidth,html:node.outerHTML.slice(0,180)
  }))}));
}
