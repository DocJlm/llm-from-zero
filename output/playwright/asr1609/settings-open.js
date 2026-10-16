async page => { await page.getByRole('button',{name:'阅读设置',exact:true}).click(); return await page.locator('#reading-preferences').innerText(); }
