async page => {
 await page.goto('http://127.0.0.1:4214/llm-from-zero/zh-cn/papers/hunyuan3d25');await page.locator('.reading-toolbar').waitFor();await page.setViewportSize({width:320,height:900});
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').fill('22');await page.keyboard.press('Escape');
 const group=page.getByRole('group',{name:'公式，较宽时可左右滚动',exact:true}).nth(1);await group.focus();
 const before=await group.evaluate(e=>({left:e.scrollLeft,width:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex')}));
 if(!(before.scroll>before.width&&before.tabindex==='0'))throw Error(JSON.stringify(before));
 await page.keyboard.press('ArrowRight');await page.waitForTimeout(180);const after=await group.evaluate(e=>e.scrollLeft);if(!(after>before.left))throw Error('keyboard did not scroll formula');
 await page.screenshot({path:'output/playwright/hunyuan-3d-formal/formula-keyboard-320.png',animations:'disabled'});
 return {passed:true,viewport:320,font:22,formula:2,before,after,keyboard_scroll:true};
}
