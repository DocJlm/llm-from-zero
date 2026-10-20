async page => {
  const expected="The resource http://127.0.0.1:4197/llm-from-zero/assets/inter-roman-latin.Di8DUHzh.woff2 was preloaded using link preload but not used within a few seconds from the window's load event. Please make sure it has an appropriate `as` value and it is preloaded intentionally.";
  const d=page.capabilityQA;
  const fonts=await page.evaluate(()=>({status:document.fonts.status,latinReady:document.fonts.check('16px Inter','ABC 0123'),family:getComputedStyle(document.body).fontFamily}));
  return {passed:d.errors.length===0&&d.failedRequests.length===0&&d.badResponses.length===0&&d.console.every(m=>m.type==='warning'&&m.text===expected)&&fonts.status==='loaded'&&fonts.latinReady,scope:'final diagnostic snapshot; exact font preload warnings retained, not reported as zero',fonts,diagnostics:d};
}
