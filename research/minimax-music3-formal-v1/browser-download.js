async page => {
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab142完整练习包',exact:true}).click()]);const path='output/playwright/minimax-music3-formal/download-music-hierarchy-v1.zip';await download.saveAs(path)
 const error=await download.failure();if(error)throw new Error(error)
 const report={passed:true,filename:download.suggestedFilename(),saved_path:path,url:download.url()};page.__musicAudit.download=report;return report
}
