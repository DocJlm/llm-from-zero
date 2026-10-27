async page => {
 const el=page.locator('[data-spatial-camera] .ss-scroll');await el.scrollIntoViewIfNeeded();await el.focus();
 const before=await el.evaluate(e=>({left:e.scrollLeft,max:e.scrollWidth-e.clientWidth,focused:e===document.activeElement}));
 await page.keyboard.press('ArrowRight');await page.keyboard.press('ArrowRight');await page.waitForTimeout(250);
 const after=await el.evaluate(e=>({left:e.scrollLeft,max:e.scrollWidth-e.clientWidth,focused:e===document.activeElement}));
 return {before,after,native_right_arrow_moved:after.left>before.left};
}
