async page => {
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'Lab143完整练习包',exact:true}).click()]);const path='output/playwright/minimax-speech-formal/v2/download-reference-voice-v1.zip';await download.saveAs(path)
 const error=await download.failure();if(error)throw new Error(error)
 const report={passed:true,filename:download.suggestedFilename(),saved_path:path,url:download.url()};page.__speechAudit.download=report;return report
}
