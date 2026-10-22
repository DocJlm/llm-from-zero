async page => {
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab137完整练习包',exact:true}).click()]);const path='output/playwright/minimax-m1-formal/v1/download-cispo-weights-v2.zip';await download.saveAs(path)
 const error=await download.failure();if(error)throw new Error(error)
 const report={passed:true,filename:download.suggestedFilename(),saved_path:path,url:download.url()};page.__mmAudit.download=report;return report
}
