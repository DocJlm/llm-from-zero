async page => {
 const audit=page.__hunyuanAudit;if(audit.errors.length)throw Error('Page errors '+JSON.stringify(audit.errors));return {passed:true,audit,url:page.url()}
}
