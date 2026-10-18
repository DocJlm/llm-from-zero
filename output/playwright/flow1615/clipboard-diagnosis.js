async page => {
  const widget=page.locator('[data-flow-mode="path"]');
  const expected=await widget.locator('.raw-record pre').textContent();
  const actual=await page.evaluate(()=>navigator.clipboard.readText());
  let diff=0;while(diff<Math.min(expected.length,actual.length)&&expected[diff]===actual[diff])diff++;
  const status=await widget.locator('.copy-status').textContent();
  const normalizedEqual=actual.replace(/\r\n/g,'\n')===expected.replace(/\r\n/g,'\n');
  let parsedEqual=false,parseError=null;
  try{parsedEqual=JSON.stringify(JSON.parse(actual))===JSON.stringify(JSON.parse(expected))}catch(e){parseError=String(e)}
  return {passed:true,expectedLength:expected.length,actualLength:actual.length,diffIndex:diff,
    expectedAroundDifference:expected.slice(Math.max(0,diff-20),diff+50),actualAroundDifference:actual.slice(Math.max(0,diff-20),diff+50),
    copyStatus:status,normalizedEqual,parsedEqual,parseError,diagnostics:page.flowQA};
}
