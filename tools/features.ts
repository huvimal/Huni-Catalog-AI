/** Writes the features of every training and validation pair for tools/train.py. Test pairs are never written. */
import { writeFileSync } from 'node:fs'
import { pairs, SETS, type SetName } from '../bench/data'
import { compare, Rarity } from '../src/engine/features'

const out = (Object.keys(SETS) as SetName[]).flatMap((set) => {
  const parts = { train: pairs(set, 'train'), valid: pairs(set, 'valid') }, r = new Rarity([...parts.train, ...parts.valid].flatMap((p) => [p.a, p.b]))
  return Object.entries(parts).flatMap(([part, list]) => list.map((p) => ({ set, part, same: p.same, x: compare(r.card(p.a), r.card(p.b)).map((v) => +v.toFixed(4)) })))
})
writeFileSync(process.argv[2]!, JSON.stringify(out))
