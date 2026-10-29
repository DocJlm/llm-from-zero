async page => {
 await page.goto('http://127.0.0.1:4234/llm-from-zero/zh-cn/labs/revision-ledger');await page.locator('[data-revision-ledger]').waitFor();
 const rows=[];
 const sample=async label=>rows.push({label,...await page.locator('[data-ledger-step]').evaluate(e=>({value:e.value,max:e.max,label:e.closest('label').textContent,answer:document.querySelector('[data-ledger-answer]').textContent}))});
 await sample('default');await page.locator('[data-ledger-cancel="1"]').check();await sample('cancel1');await page.locator('[data-ledger-cancel="3"]').check();await sample('cancel1and3');
 await page.locator('[data-ledger-step]').focus();await page.keyboard.press('End');await sample('afterEnd');
 await page.locator('[data-ledger-cancel="1"]').uncheck();await sample('uncheck1');await page.locator('[data-ledger-reset]').click();await sample('reset');
 return {rows,audit:page.__mistralGeneralAudit};
}
