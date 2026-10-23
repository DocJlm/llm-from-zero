async page => {
 const sb=page.locator('[data-sparse-blocks]'),pm=page.locator('[data-probability-merge]'),states=[];
 async function check(name,root,expected){const actual={};for(const [k,v]of Object.entries(expected)){actual[k]=(await root.locator(`[data-value="${k}"]`).innerText()).trim();if(actual[k]!==v)throw new Error(JSON.stringify({name,k,actual:actual[k],expected:v}));}states.push({name,actual});}
 await sb.getByRole('button',{name:'恢复选块算例'}).click();
 await check('default',sb,{selected:'0、4',tokens:'4',future:'0'});
 await sb.locator('[data-control="future"]').check();await check('future-error',sb,{selected:'4、5',tokens:'2',future:'1'});
 await sb.locator('[data-control="topk"]').selectOption('1');await check('current-uses-budget',sb,{selected:'4',tokens:'2',future:'0'});
 await sb.getByRole('button',{name:'恢复选块算例'}).click();await sb.getByRole('button',{name:'GQA组2',exact:true}).click();await check('group2',sb,{selected:'1、4',tokens:'4',future:'0'});
 if(await sb.getByRole('button',{name:'GQA组2',exact:true}).getAttribute('aria-pressed')!=='true')throw new Error('group pressed');
 await sb.locator('[data-control="query"]').focus();await sb.locator('[data-control="query"]').press('Home');await check('first-query',sb,{selected:'0',tokens:'1',future:'0'});
 await sb.locator('[data-control="query"]').press('End');await check('last-query',sb,{selected:'1、5',tokens:'4',future:'0'});
 await sb.getByRole('button',{name:'恢复选块算例'}).click();await sb.locator('[data-control="block-size"]').selectOption('3');await check('block3',sb,{selected:'0、3',tokens:'4',future:'0'});
 await sb.locator('[data-control="block-size"]').selectOption('4');await check('block4',sb,{selected:'0、2',tokens:'6',future:'0'});
 await sb.locator('[data-control="topk"]').selectOption('3');await check('all-causal-blocks',sb,{selected:'0、1、2',tokens:'10',future:'0'});
 await sb.getByRole('button',{name:'恢复选块算例'}).click();
 await pm.getByRole('button',{name:'恢复概率算例'}).click();await check('mean',pm,{correct:'55.00%',wrong:'60.00%',difference:'5.00个百分点'});
 await pm.locator('[data-control="head-a"]').focus();await pm.locator('[data-control="head-a"]').press('Home');await check('mean-headA1',pm,{correct:'10.50%',wrong:'4.78%',difference:'5.72个百分点'});
 await pm.getByRole('button',{name:'恢复概率算例'}).click();await pm.getByRole('button',{name:'先截取还是先平均',exact:true}).click();await check('support',pm,{correct:'61.11%',wrong:'75.00%',difference:'13.89个百分点'});
 await pm.locator('[data-control="mass-a"]').focus();await pm.locator('[data-control="mass-a"]').press('Home');await pm.locator('[data-control="mass-b"]').focus();await pm.locator('[data-control="mass-b"]').press('Home');await check('equal-support-mass',pm,{correct:'61.11%',wrong:'61.11%',difference:'0.00个百分点'});
 await pm.getByRole('button',{name:'分块输出怎么合并',exact:true}).click();await check('combine9',pm,{correct:'9.000',wrong:'5.000',difference:'4.000'});
 await pm.locator('[data-control="ratio"]').focus();await pm.locator('[data-control="ratio"]').press('Home');await check('combine1',pm,{correct:'5.000',wrong:'5.000',difference:'0.000'});
 await pm.locator('[data-control="ratio"]').press('End');await check('combine20',pm,{correct:'9.524',wrong:'5.000',difference:'4.524'});
 await pm.getByRole('button',{name:'恢复概率算例'}).click();await check('reset',pm,{correct:'55.00%',wrong:'60.00%',difference:'5.00个百分点'});
 const report={passed:true,states};page.__msaAudit.interactions=report;return report;
}
