async page => {
 await page.setViewportSize({width:1365,height:900});await page.goto('http://127.0.0.1:4231/llm-from-zero/zh-cn/labs/doorway-world');await page.locator('.reading-toolbar').waitFor();await page.waitForLoadState('networkidle');
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').focus();await page.keyboard.press('End');await page.keyboard.press('Escape');await page.locator('.vp-doc a[href$="#spatial-evaluation"]').click();
 const rows=[];for(let i=0;i<25;i++){rows.push(await page.evaluate(()=>({time:performance.now(),url:location.href,scrollY,target:document.getElementById('spatial-evaluation')?.getBoundingClientRect().top,cameraHeight:document.querySelector('[data-spatial-camera]')?.getBoundingClientRect().height,evaluationHeight:document.querySelector('[data-spatial-evaluation]')?.getBoundingClientRect().height})));await page.waitForTimeout(80)}
 if(rows.at(-1).target<0||rows.at(-1).target>280)throw Error(JSON.stringify(rows.at(-1)));return {passed:true,rows,audit:page.__seedSpatialAudit};
}
