async page => {
 await page.setViewportSize({width:390,height:844});await page.goto('http://127.0.0.1:4210/llm-from-zero/zh-cn/models/hunyuan-ocr');await page.locator('.vp-doc h1').waitFor();
 await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').getByRole('link',{name:'实验手册',exact:true}).click();await page.waitForFunction(()=>location.pathname.endsWith('/zh-cn/labs/'));
 const link=page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/labs/faithful-cells"]').first();await link.click();await page.waitForFunction(()=>location.pathname.endsWith('/zh-cn/labs/faithful-cells'));await page.locator('[data-ocr-faithful]').waitFor();
 const menu=page.getByRole('button',{name:'目录',exact:true});await menu.click();const active=page.locator('#VPSidebarNav a[href="/llm-from-zero/zh-cn/labs/faithful-cells"]');await active.scrollIntoViewIfNeeded();if(!await active.isVisible())throw Error('Missing current sidebar link');
 const file='output/playwright/hunyuan-ocr-formal/mobile-sidebar-v1.png';await page.screenshot({path:file,animations:'disabled'});
 await active.click();await page.waitForFunction(()=>document.querySelector('[aria-controls="VPSidebarNav"]').getAttribute('aria-expanded')==='false');
 return {passed:true,menu_to_directory:true,directory_to_lab:true,current_sidebar_click_closes:true,screenshots:[file],url:page.url()};
}
