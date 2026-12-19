import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Product } from '../src/engine/features'

/** Labelled product pairs of the DeepMatcher benchmark (Mudgal et al., SIGMOD 2018), from the copy in megagonlabs/ditto. Downloaded when needed. */
const dir = process.env.DITTO ?? join(import.meta.dirname, 'cache', 'ditto')
export const SETS = { 'Abt-Buy': 'Textual/Abt-Buy', 'Amazon-Google': 'Structured/Amazon-Google', 'Walmart-Amazon': 'Structured/Walmart-Amazon' } as const
export type SetName = keyof typeof SETS
export interface Pair { a: Product; b: Product; same: boolean }
export function pairs(set: SetName, part: 'train' | 'valid' | 'test'): Pair[] {
  if (!existsSync(dir)) execFileSync('git', ['clone', '-q', '--depth', '1', 'https://github.com/megagonlabs/ditto', dir], { stdio: 'inherit' })
  const product = (text: string): Product => {
    const f = Object.fromEntries([...text.matchAll(/COL (\S+) VAL (.*?)(?= COL \S+ VAL |$)/g)].map((m) => [m[1]!, m[2]!.trim()]))
    const { name, title, price, ...rest } = f as Record<string, string>
    return { name: name ?? title ?? '', more: Object.values(rest).join(' '), price: Number(price) || null }
  }
  return readFileSync(join(dir, 'data', 'er_magellan', SETS[set], `${part}.txt`), 'utf8').trim().split('\n').map((l) => { const [a, b, y] = l.split('\t'); return { a: product(a!), b: product(b!), same: y === '1' } })
}
