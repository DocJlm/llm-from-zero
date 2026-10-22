async page => {
 await page.setViewportSize({width:390,height:844});await page.waitForLoadState('networkidle');
 const pre=page.locator('.vp-doc pre').filter({hasText:'python -B -X utf8 score-responses.py'});
 await pre.evaluate(el=>scrollTo(0,scrollY+el.getBoundingClientRect().top-100));
 const result=await pre.evaluate(el=>({tag:el.parentElement.tagName,parentClass:el.parentElement.className,client:el.clientWidth,scroll:el.scrollWidth,overflow:getComputedStyle(el).overflowX,bodyWidth:document.documentElement.scrollWidth,viewport:document.documentElement.clientWidth}));
 const path='output/playwright/minimax01-formal/v2/code-before-390.png';await page.screenshot({path});return {before:true,...result,screenshot:path};
}
