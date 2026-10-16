async page => ({pager:await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot(),related:await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).innerText()})
