async page => {
 const audit=page.__deliveryAudit;if(!audit)throw Error('missing runtime audit');
 const unexpected=audit.failed.filter(x=>!(x.failure?.errorText==='net::ERR_ABORTED'&&x.url.endsWith('seed-delivery-companion-v1.zip')));
 if(audit.errors.length||audit.console.length||audit.badResponses.length||unexpected.length)throw Error(JSON.stringify(audit));
 return {passed:true,unexpected_errors:0,expected_download_handoffs:audit.failed.length,audit,url:page.url()};
}
