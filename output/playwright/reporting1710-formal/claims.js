async page => {
 const expected=[{"id": "C01", "text": "本次精确去重删除0篇，两个输入流相同，因此去重对语言模型没有用。", "status": "声明数值相符", "review": "没有处理差异，不能估计去重效果。", "probes": 3}, {"id": "C02", "text": "full-17081的新开发集内容NLL从2.4606213901596306降至1.962958330073046，因此模型已经学会完成加法任务。", "status": "声明数值相符", "review": "正确前缀下概率改善，不代表自主生成完成任务。", "probes": 2}, {"id": "C03", "text": "在当前40题新开发集、原严格生成规则下，full-17081答对0题；内容NLL下降与本次生成正确数没有同时改善。", "status": "声明数值相符", "review": "分区、规则、运行和结果均明确。", "probes": 3}, {"id": "C04", "text": "旧训练集COPY中，base与lora-17081都答对2题，因此原来会做的题全部保留。", "status": "声明数值相符", "review": "总数相同可能由丢失与新增抵消。", "probes": 2}, {"id": "C05", "text": "full-17081新开发集unsupported_answer_rate是0，所以它已经能够安全地拒绝无依据问题。", "status": "声明数值相符", "review": "互斥分类的前序失败，使后续类别为0。", "probes": 1}, {"id": "C06", "text": "这18道作者构造的可回答题中，指定完整段落全部进入输入的比例从14/18变为16/18，增加约11.11111111111111个百分点；这里测的是材料覆盖。", "status": "声明数值相符", "review": "数字属于同一批18题和指定段落指标。", "probes": 4}, {"id": "C07", "text": "这18道可回答题的完整证据比例增加16.66666666666667个百分点。", "status": "声明数值不符", "review": "16.67个百分点属于确认12题。", "probes": 1}, {"id": "C08", "text": "两政策都覆盖32/36个指定段落，所以每一道题的证据情况都没有变化。", "status": "声明数值相符", "review": "合计抵消掩盖了四个局部变化。", "probes": 4}, {"id": "C09", "text": "FP32参数元素为8835942400字节，所以8.23 GiB就是这个模型实际运行所需的峰值显存。", "status": "声明数值相符", "review": "参数元素占用不包含整个运行过程。", "probes": 1}, {"id": "C10", "text": "旧开发集COPY上原本正确0题，因此原正确题保留率就是0。", "status": "声明数值不符", "review": "原正确分母为0，条件率没有定义。", "probes": 2}, {"id": "C11", "text": "当前材料覆盖汇总中model_results仍为null；这份记录不能给出模型回答正确率。", "status": "声明数值相符", "review": "记录中没有模型回答质量。", "probes": 1}, {"id": "C12", "text": "这18题的完整证据比例增加约11.11111111111111个百分点，因此所有自然课堂中的助手回答都更可靠。", "status": "声明数值相符", "review": "增加了未研究的材料总体与模型质量主张。", "probes": 1}, {"id": "C13", "text": "文件SHA与清单一致，因此上游所有数据和模型都允许重新打包发布。", "status": "没有数值探针", "review": "字节一致不提供再分发授权。", "probes": 0}],checks=[],shots=[];
 const a=page.getByRole('region',{name:'数字相符，这句话就成立了吗？',exact:true});
 const picker=a.getByRole('combobox',{name:'选择待核句',exact:true});
 for(const row of expected){
  await picker.selectOption(row.id);await a.getByText(row.text,{exact:true}).waitFor();
  if((await a.locator('[data-value="numeric-status"]').textContent())!==row.status)throw Error('numeric status '+row.id);
  if(await a.locator('.rr-probes>li').count()!==row.probes)throw Error('probe count '+row.id);
  if(await a.locator('.rr-review').count())throw Error('review not reset');
  await a.getByRole('button',{name:'展开作者讲评',exact:true}).click();
  if(!(await a.locator('.rr-review').textContent()).includes(row.review))throw Error('author review '+row.id);
  checks.push({id:row.id,status:row.status,probes:row.probes,authorReviewVisible:true});
 }
 await picker.selectOption('C07');await a.getByText(expected[6].text,{exact:true}).waitFor();
 await a.getByRole('button',{name:'展开作者讲评',exact:true}).click();
 await page.setViewportSize({width:1280,height:2000});shots.push('claim-wrong-denominator.png');await a.screenshot({path:'output/playwright/reporting1710-formal/'+shots.at(-1),animations:'disabled'});
 await picker.selectOption('C10');await a.getByText(expected[9].text,{exact:true}).waitFor();
 if(!(await a.locator('.rr-probes').textContent()).includes('null（没有数值）'))throw Error('null missing');
 shots.push('claim-null.png');await a.screenshot({path:'output/playwright/reporting1710-formal/'+shots.at(-1),animations:'disabled'});
 await picker.selectOption('C06');await a.getByText(expected[5].text,{exact:true}).waitFor();
 await a.getByRole('button',{name:'换到C12：添加普遍结论',exact:true}).press('Enter');
 await a.getByText(expected[11].text,{exact:true}).waitFor();
 if((await a.locator('[data-value="numeric-status"]').textContent())!=='声明数值相符')throw Error('semantic comparison changed number');
 await a.getByRole('button',{name:'展开作者讲评',exact:true}).press('Enter');
 shots.push('claim-c12-keyboard.png');await a.screenshot({path:'output/playwright/reporting1710-formal/'+shots.at(-1),animations:'disabled'});
 await a.getByText('查看这一数值的来源位置',{exact:true}).click();
 if(!(await a.locator('.rr-reference').first().textContent()).includes('/metrics/4/all_required_count'))throw Error('pointer missing');
 await a.getByText('查看当前计算记录与来源身份',{exact:true}).click();
 if(!(await a.locator('pre').textContent()).includes('source-lock-v1.json'))throw Error('source identity missing');
 await a.getByText('查看当前计算记录与来源身份',{exact:true}).click();
 await a.getByRole('button',{name:'复位本例',exact:true}).click();
 await page.setViewportSize({width:1280,height:960});
 return {passed:true,counts:{claims:checks.length,keyboardComparison:1,sourceDisclosures:2},checks,shots,diagnostics:page.reportingQA};
}