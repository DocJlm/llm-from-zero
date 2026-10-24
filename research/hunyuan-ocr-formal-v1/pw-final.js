async page => {
 return {passed:page.__ocrAudit.errors.length===0&&page.__ocrAudit.console.length===0,audit:page.__ocrAudit,url:page.url()};
}
