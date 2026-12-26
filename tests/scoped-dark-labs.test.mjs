import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { parse, compileStyle } from '@vue/compiler-sfc'

// A standalone :global(.dark) followed by a local selector used to emit
// just ".dark". The component's own light variable then won on the element.
for (const [component, local, variable, value] of [
  ['QwenStorage', 'storage', '--base', '#76c9ed'],
  ['QwenStorage', 'storage', '--table', '#ffae70'],
  ['SpeechGenerationLab', 'generation-lab', '--warm', '#d6a660'],
  ['VideoTimeLab', 'video-lab', '--amber', '#dcb273'],
  ['SpeechWeights', 'speech-weights', '--a', '#8ec3ff'],
  ['DocumentSplits', 'split-desk', '--ink', '#b0e7d9'],
  ['GitVersions', 'git-versions', '--ink', '#a7e6d4']
]) {
  test(component + ' applies ' + variable + ' to the scoped root in dark mode', () => {
    const filename = component + '.vue'
    const file = new URL('../docs/.vitepress/theme/components/' + filename, import.meta.url)
    const { descriptor, errors } = parse(readFileSync(file, 'utf8'), { filename })
    assert.deepEqual(errors, [])
    const styles = descriptor.styles.filter(style => style.scoped)
    assert.ok(styles.length > 0)
    const selectors = []
    for (const style of styles) {
      const result = compileStyle({
        filename, id: 'data-v-probe', source: style.content, scoped: true, isProd: true
      })
      assert.deepEqual(result.errors, [])
      result.rawResult.root.walkDecls(variable, decl => {
        if (decl.value === value) selectors.push(decl.parent.selector)
      })
    }
    assert.deepEqual(selectors, ['.dark .' + local + '[data-v-probe]'])
  })
}
