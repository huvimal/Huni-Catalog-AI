/** Scores the matcher on labelled pairs of real shop catalogues. The test pairs were not used for training or for any setting. */
import { readFileSync, writeFileSync } from 'node:fs'
import { compare, Rarity, words, type Product } from '../src/engine/features'
import { Finder, score, type Model } from '../src/engine/match'
import main from '../src/model.json'
import { pairs, SETS, type Pair, type SetName } from './data'

const transfer = JSON.parse(readFileSync(new URL('transfer.json', import.meta.url), 'utf8')) as Record<SetName, Model>
/** F1 on the same test pairs as printed in the Ditto paper (Li et al., VLDB 2021), table 5. Both were trained for each dataset separately. */
const PAPER: Record<SetName, [earlier: number, ditto: number]> = { 'Abt-Buy': [62.8, 89.33], 'Amazon-Google': [70.7, 75.58], 'Walmart-Amazon': [73.6, 86.76] }
const pc = (x: number) => (100 * x).toFixed(1)
function rate(list: Pair[], says: boolean[]) {
  const hit = list.filter((p, i) => p.same && says[i]).length, said = says.filter(Boolean).length, real = list.filter((p) => p.same).length
  return { f1: said + real ? (2 * hit) / (said + real) : 0, precision: said ? hit / said : 0, recall: hit / real }
}
const share = (p: Pair) => { const a = new Set(words(p.a.name)), b = new Set(words(p.b.name)); let n = 0; for (const w of a) if (b.has(w)) n++; return n / (a.size + b.size - n || 1) }
const key = (p: Product) => `${p.name}|${p.more}|${p.price}`
const rows: string[] = [], detail: string[] = [], found: string[] = []
let time = 0, count = 0
for (const set of Object.keys(SETS) as SetName[]) {
  const test = pairs(set, 'test'), known = [...pairs(set, 'train'), ...pairs(set, 'valid')], all = [...known, ...test], r = new Rarity(all.flatMap((p) => [p.a, p.b]))
  const start = performance.now(), x = test.map((p) => compare(r.card(p.a), r.card(p.b))), ours = rate(test, x.map((v) => score(main as Model, v) >= main.cut))
  time += performance.now() - start; count += test.length
  const unseen = rate(test, x.map((v) => score(transfer[set], v) >= transfer[set].cut))
  const cuts = Array.from({ length: 19 }, (_, i) => (i + 1) / 20), cut = cuts.map((c) => [rate(known, known.map((p) => share(p) >= c)).f1, c] as const).sort((a, b) => b[0] - a[0])[0]![1], simple = rate(test, test.map((p) => share(p) >= cut))
  rows.push(`| ${set} | ${test.length.toLocaleString('en')} | ${pc(simple.f1)} | **${pc(ours.f1)}** | ${pc(unseen.f1)} | ${PAPER[set][0].toFixed(1)} | ${PAPER[set][1].toFixed(1)} |`)
  detail.push(`| ${set} | ${pc(ours.precision)}% | ${pc(ours.recall)}% |`)
  const right = [...new Map(all.map((p) => [key(p.b), p.b])).values()], cards = right.map((p) => r.card(p)), finder = new Finder(cards), same = all.filter((p) => p.same)
  found.push(`| ${set} | ${right.length.toLocaleString('en')} | ${pc(same.filter((p) => finder.near(r.card(p.a), 10).some((i) => key(right[i]!) === key(p.b))).length / same.length)}% |`)
}
const report = `# Results

F1 on the test pairs of the [DeepMatcher benchmark](https://github.com/megagonlabs/ditto), real catalogues of electronics, software and household shops. Higher is better; 100 is perfect.

| Catalogues | Test pairs | Shared words only | Huni Catalog | Huni Catalog, shop never seen | DM+ | Ditto |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
${rows.join('\n')}

"Shop never seen" is a model trained on the other two pairs of catalogues only. Figures for DM+, the best earlier methods, and Ditto, a fine-tuned language model, are from table 5 of the [Ditto paper](https://arxiv.org/abs/2004.00584), where each was trained on the dataset it is tested on.

| Catalogues | Right when it says "same" | Share of the real matches it finds |
| --- | ---: | ---: |
${detail.join('\n')}

## Does the search offer the right product at all?

Before scoring, the app looks up ten likely products. Share of real matches among those ten:

| Catalogues | Products searched | Right one among the ten |
| --- | ---: | ---: |
${found.join('\n')}

Comparing a pair takes ${(time / count).toFixed(2)} ms.
`
console.log(report)
if (process.argv.includes('--save')) writeFileSync(new URL('../reports/benchmark.md', import.meta.url), report)
