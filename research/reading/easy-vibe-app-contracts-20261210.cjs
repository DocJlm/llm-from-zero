// Check extracted tutorial expressions without installing an extension or requesting a model.
const ts = require(require('node:path').resolve(process.argv[2]))
const { readFileSync, writeFileSync, mkdtempSync, rmSync, rmdirSync } = require('node:fs')
const { resolve, join } = require('node:path')
const { tmpdir } = require('node:os')
const { createHash } = require('node:crypto')
const assert = require('node:assert/strict')
const read = name => JSON.parse(readFileSync(name, 'utf8'))
const hash = data => createHash('sha256').update(data).digest('hex')
const root = '.references/datawhalechina/easy-vibe/'
const path = 'docs/en/stage-3/cross-platform/vscode-extension/index.md'
const manifest = read('research/manifests/datawhalechina--easy-vibe.json')
const raw = readFileSync(root + path)
assert.equal(hash(raw), manifest.files.find(row => row.path === path).sha256)
const lines = raw.toString('utf8').split(/\r?\n/)
const original = lines.slice(492, 495).join('\n')
assert.ok(original.includes('response.stream') && original.includes('stream.markdown(chunk)'))
const quotedProvider = lines.slice(501, 508).join('\n')
assert.ok(quotedProvider.trimStart().startsWith('participant.slashCommandProvider'))
const prefix = "import * as vscode from 'vscode'\n"
const fixtures = {
  'response.ts': prefix + 'async function use(response: vscode.LanguageModelChatResponse, stream: vscode.ChatResponseStream) {\n' + original + '\n}',
  'text.ts': prefix + 'async function use(response: vscode.LanguageModelChatResponse, stream: vscode.ChatResponseStream) {\n' + original.replace('response.stream','response.text') + '\n}',
  'provider.ts': prefix + 'declare const participant: vscode.ChatParticipant\n' + quotedProvider,
}
const work = mkdtempSync(join(tmpdir(), 'lm-stream-types-'))
try {
  const filenames = Object.keys(fixtures)
  for (const name of filenames) writeFileSync(join(work, name), fixtures[name])
  const versions = []
  for (const edition of read('research/manifests/vscode-api-editions-20261210.json')) {
    const api = edition.files.find(row => row.name.endsWith('.d.ts'))
    for (const file of edition.files) assert.equal(hash(readFileSync(file.cache)), file.sha256)
    const program = ts.createProgram([resolve(api.cache), ...filenames.map(n => join(work,n))],
      {strict:true, noEmit:true, skipLibCheck:true, types:[], target:ts.ScriptTarget.ES2022, module:ts.ModuleKind.CommonJS})
    const diagnostics = ts.getPreEmitDiagnostics(program).map(d => ({
      file:require('node:path').basename(d.file.fileName), code:d.code, message:ts.flattenDiagnosticMessageText(d.messageText,'\n')
    }))
    assert.ok(diagnostics.every(d => filenames.includes(d.file)))
    assert.deepEqual(diagnostics.filter(d=>d.file==='text.ts'), [])
    assert.deepEqual(diagnostics.filter(d=>d.file==='provider.ts').map(d=>d.code),[2339])
    const stream = diagnostics.filter(d=>d.file==='response.ts')
    assert.equal(stream.length,1)
    assert.equal(stream[0].code,edition.tag==='1.90.0'?2339:2345)
    versions.push({tag:edition.tag, commit:edition.commit, diagnostics, textVariantErrors:0})
  }
  console.log(JSON.stringify({source:manifest.commit, typescript:ts.version, versions},null,2))
} finally {
  for (const name of Object.keys(fixtures)) rmSync(join(work,name),{force:true})
  rmdirSync(work)
}
