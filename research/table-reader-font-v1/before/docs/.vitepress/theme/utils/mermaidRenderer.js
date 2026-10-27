// Initialization is global in Mermaid. Serialize theme changes and rendering so
// multiple diagrams cannot borrow another render's configuration.
let queue = Promise.resolve()
let counter = 0
export function renderDiagram(source, dark) {
  const job = queue.then(async () => {
    const { default: mermaid } = await import('mermaid')
    await document.fonts.ready
    mermaid.initialize({
      startOnLoad: false,
      securityLevel: 'strict',
      suppressErrorRendering: true,
      theme: dark ? 'dark' : 'default',
      fontFamily: '"Microsoft YaHei", "PingFang SC", sans-serif',
      flowchart: { htmlLabels: false, useMaxWidth: false }
    })
    return mermaid.render(`llm0-diagram-${++counter}`, source)
  })
  queue = job.catch(() => {})
  return job
}
