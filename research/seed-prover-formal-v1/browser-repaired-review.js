async page => {
 await page.setViewportSize({width:390,height:900});await page.getByRole('button',{name:'阅读设置',exact:true}).click();
 const size=page.locator('#reading-preferences input[min="16"]');await size.focus();await size.press('End');await page.keyboard.press('Escape');
 const lab=page.locator('[data-proof-dependency]');await lab.getByRole('combobox',{name:'选择一份待检查的证据',exact:true}).selectOption('countermodel');await lab.getByRole('button',{name:'完成这份检查',exact:true}).click();
 await lab.locator('.proof-atoms').scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/seed-prover-formal-v1/repaired-countermodel-390.png',animations:'disabled'});
 if(!(await lab.locator('[data-proof-atom="H"]').innerText()).includes('假'))throw Error('H must be false after assignment check');
 if(await lab.evaluate(e=>getComputedStyle(e).fontSize)!=='22px')throw Error('widget must inherit22px');
 return {countermodel_H_label:await lab.locator('[data-proof-atom="H"]').innerText(),verdict:await lab.locator('[data-proof-status]').innerText(),
  fonts:await lab.evaluate(e=>({widget:getComputedStyle(e).fontSize,article:getComputedStyle(document.querySelector('.vp-doc')).fontSize,setting:getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size')})),
  screenshot:'output/playwright/seed-prover-formal-v1/repaired-countermodel-390.png'};
}
