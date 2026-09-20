// Reproduce five specific integration defects in already-read upstream snippets.
// No browser, network, timers, app installation or game startup is performed.
import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'

const sourcePath = path.resolve('.references/datawhalechina/easy-vibe/docs/zh-cn/stage-3/core-skills/agent-teams/index.md')
const source = fs.readFileSync(sourcePath, 'utf8')
const snippets = [...source.matchAll(/```javascript\r?\n([\s\S]*?)```/g)].map(match => match[1])
function snippet(marker) {
  const selected = snippets.filter(text => text.startsWith(marker))
  assert.equal(selected.length, 1, marker)
  return selected[0]
}
const context = vm.createContext({
  window: { addEventListener() {} },
  localStorage: { getItem() { return JSON.stringify({ player: { x: 9 }, currentMapId: 'forest' }) } },
  setTimeout() { throw new Error('This audit does not schedule timers') },
}, { codeGeneration: { strings: false, wasm: false } })
for (const marker of ['// battle.js', '// dialog.js', '// audio.js', '// game.js']) {
  vm.runInContext(snippet(marker), context, { timeout: 1000 })
}
const observed = JSON.parse(vm.runInContext(`JSON.stringify((() => {
  const player = {name:'p', level:1, attack:100, hp:50, maxHp:50, exp:0, maxExp:100000};
  const monster = {name:'m', level:1, defense:1, hp:1};
  const battle = new BattleSystem(player, monster);
  const skill = {name:'hit', power:40};
  battle.playerAttack(skill);
  const firstExp = player.exp;
  battle.playerAttack(skill);

  const game = Object.create(Game.prototype);
  game.player = {x:1};
  game.mapRenderer = {player:game.player};
  game.questSystem = {completedQuests:[]};
  game.loadGame();

  let audioError = null;
  try { new AudioManager().playBgm('battle'); } catch (error) { audioError = error.name; }

  const dialog = new DialogSystem();
  let rendered = 0, completed = 0;
  dialog.renderDialog = () => rendered++;
  dialog.showDialog(() => [{text:'expected next message'}], () => completed++);

  const quest = new QuestSystem();
  for (const name of ['a','b']) {
    quest.quests[name] = {objectives:[{type:'kill', target:'slime', required:1}], rewards:{}};
    quest.acceptQuest(name);
  }
  quest.updateProgress('kill','slime');
  return {
    repeatedVictory: {firstExp, secondExp:player.exp, state:battle.state},
    restoredPlayer: {gameX:game.player.x, rendererX:game.mapRenderer.player.x,
                     sameObject:game.player===game.mapRenderer.player},
    playBgmBeforeInit: audioError,
    functionDialog: {rendered, completed},
    questMutation: {completed:quest.completedQuests, active:quest.activeQuests,
                    secondProgress:quest.quests.b.objectives[0].current ?? 0}
  };
})())`, context, { timeout: 1000 }))
assert.deepEqual(observed.repeatedVictory, { firstExp:55, secondExp:110, state:'victory' })
assert.deepEqual(observed.restoredPlayer, { gameX:9, rendererX:1, sameObject:false })
assert.equal(observed.playBgmBeforeInit, 'TypeError')
assert.deepEqual(observed.functionDialog, { rendered:0, completed:1 })
assert.deepEqual(observed.questMutation, { completed:['a'], active:['b'], secondProgress:0 })
const result = {
  source: 'datawhalechina/easy-vibe@130e9b75b28b524e8cc74e615fd9733a4e2b330d',
  sourcePath: path.relative(process.cwd(), sourcePath).replaceAll('\\', '/'),
  sha256: createHash('sha256').update(source).digest('hex'),
  scope: 'Five in-memory snippet checks only; no full game/browser/team/model execution',
  observed,
}
fs.writeFileSync('research/reading/easy-vibe-agent-teams-code-audit.json', JSON.stringify(result, null, 2) + '\n')
console.log(JSON.stringify(observed, null, 2))
