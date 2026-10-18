async page => {
  const checks=[],rows=[],modes=['path','average','convert','coupling','solver','denominator'];
  const assert=(v,m)=>{if(!v)throw Error(m)};
  try {
    for(const mode of modes){
      const widget=page.locator('[data-flow-mode="'+mode+'"]'),summary=widget.locator('.raw-record summary');
      if(await widget.locator('.raw-record').evaluate(e=>e.open))await summary.click();
      await summary.focus();await summary.press('Enter');
      assert(await widget.locator('.raw-record').evaluate(e=>e.open),'keyboard opens '+mode);
      const expected=await widget.locator('.raw-record pre').textContent();
      await widget.getByRole('button',{name:'复制当前记录',exact:true}).click();
      await widget.locator('.copy-status').filter({hasText:'已复制当前记录'}).waitFor();
      const actual=await page.evaluate(()=>navigator.clipboard.readText());
      assert(actual.replace(/\r\n/g,'\n')===expected.replace(/\r\n/g,'\n'),'clipboard complete text '+mode);
      const decoded=JSON.parse(actual);
      assert(JSON.stringify(decoded)===JSON.stringify(JSON.parse(expected)),'parsed full record '+mode);
      assert(decoded.mode===mode&&decoded.model_runs===0&&decoded.sources.length===5,'identity and scope '+mode);
      rows.push({mode,expectedLength:expected.length,clipboardLength:actual.length,platformCRLF:actual.includes('\r\n'),completeTextAndJSONEqual:true});
      await summary.focus();await summary.press('Enter');checks.push('keyboard record and real clipboard '+mode);
    }
    assert(!page.flowQA.errors.length&&!page.flowQA.warnings.length&&!page.flowQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,rows,diagnostics:page.flowQA,scope:'resume remaining record checks only; preceding24 controls not rerun',
      correction:'cb251a established Windows clipboard CRLF; compare complete normalized text and complete parsed JSON, no field omissions or product code change'};
  }catch(error){return {passed:false,checks,rows,error:String(error),diagnostics:page.flowQA}}
}
