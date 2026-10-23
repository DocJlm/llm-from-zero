async page => {
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab139完整练习包',exact:true}).click()]);const path='output/playwright/minimax-followups-formal/v1/download-workflow-selection-v1.zip';await download.saveAs(path)
 const error=await download.failure();if(error)throw new Error(error)
 const report={passed:true,filename:download.suggestedFilename(),saved_path:path,url:download.url()};page.__mmAudit.download=report;return report
}
