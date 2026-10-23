async page => {
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab141完整练习包',exact:true}).click()]);const path='output/playwright/minimax-h3-formal/download-av-layout-v1.zip';await download.saveAs(path)
 const error=await download.failure();if(error)throw new Error(error)
 const report={passed:true,filename:download.suggestedFilename(),saved_path:path,url:download.url()};page.__h3Audit.download=report;return report
}
