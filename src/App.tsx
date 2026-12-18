import { useEffect, useMemo, useRef, useState } from 'react'
import { guess, productsOf, type Columns } from './columns'
import type { Product } from './engine/features'
import { texts, type Lang, type T } from './i18n'
import type { Done, Job } from './match.worker'
import { parseTable, save, type Table } from './table'

type Side = 'a' | 'b'
type Book = { table: Table; columns: Columns }
type Zone = 'sure' | 'check' | 'weak'
const firstLang = (): Lang => ((new URLSearchParams(location.search).get('lang') ?? navigator.language).startsWith('en') ? 'en' : 'vi')
const zoneOf = (s: number): Zone => (s >= 0.7 ? 'sure' : s >= 0.38 ? 'check' : 'weak')

export default function App() {
  const [lang, setLang] = useState(firstLang), t = texts[lang]
  const [books, setBooks] = useState<Record<Side, Book> | null>(null), [answer, setAnswer] = useState<{ of: object; done: Done } | null>(null), [problem, setProblem] = useState(false)
  /** What the person decided for a product of A: the product of B it belongs to, or -1 for none. */
  const [choice, setChoice] = useState<Map<number, number>>(new Map()), [swap, setSwap] = useState<Map<number, number>>(new Map())
  const worker = useRef<Worker | null>(null), job = useRef(0), asked = useRef<object | null>(null)
  useEffect(() => { document.documentElement.lang = lang; document.title = `Huni Catalog: ${t.title}` }, [lang, t])
  useEffect(() => { const w = new Worker(new URL('./match.worker.ts', import.meta.url), { type: 'module' }); w.onmessage = ({ data }: MessageEvent<Done>) => { if (data.id === job.current) setAnswer({ of: asked.current!, done: data }) }; worker.current = w; return () => w.terminate() }, [])
  const load = async () => { const [a, b] = await Promise.all((['a', 'b'] as const).map(async (s) => { const table = parseTable(await (await fetch(`./shop-${s}.csv`)).text(), `shop-${s}.csv`); return { table, columns: guess(table) } })); setBooks({ a: a!, b: b! }) }
  const started = useRef(false)
  useEffect(() => { if (!started.current) { started.current = true; void load().catch(() => setProblem(true)) } }, [])
  const goods = useMemo(() => books && { a: productsOf(books.a.table, books.a.columns), b: productsOf(books.b.table, books.b.columns) }, [books])
  useEffect(() => { if (!goods) return; asked.current = goods; setChoice(new Map()); setSwap(new Map()); worker.current!.postMessage({ id: ++job.current, left: goods.a, right: goods.b } satisfies Job) }, [goods])

  // An answer belongs to the catalogues it was worked out for. Rows of older ones must never meet newer products.
  const done = answer && answer.of === goods ? answer.done : null

  const open = async (side: Side, file?: File) => {
    if (!file || !books) return
    try { if (file.size > 30e6) throw new Error(); const table = parseTable(await file.text(), file.name); if (table.rows.length > 20000) throw new Error(); setBooks({ ...books, [side]: { table, columns: guess(table) } }); setProblem(false) } catch { setProblem(true) }
  }
  const set = (a: number, b: number | null) => setChoice((old) => { const m = new Map(old); if (b === null) m.delete(a); else { if (b >= 0) for (const [k, v] of m) if (v === b) m.delete(k); m.set(a, b) } return m })
  const links = useMemo(() => (done?.links ?? []).map((l) => { const b = swap.get(l.a); return b === undefined ? l : (done!.others.get(l.a)!.find((o) => o.b === b) ?? l) }), [done, swap])
  const accepted = [...choice].filter(([, b]) => b >= 0), usedA = new Set(accepted.map(([a]) => a)), usedB = new Set(accepted.map(([, b]) => b))
  const onlyA = goods?.a.map((_, i) => i).filter((i) => !usedA.has(i)) ?? [], onlyB = goods?.b.map((_, i) => i).filter((i) => !usedB.has(i)) ?? []
  const csv = () => {
    const { a, b } = books!, blank = (x: Table) => x.columns.map(() => ''), sure = new Map(links.map((l) => [`${l.a}-${l.b}`, l.score]))
    save('matched-products.csv', [['status', 'sureness', ...a.table.columns.map((c) => `A ${c}`), ...b.table.columns.map((c) => `B ${c}`)], ...accepted.map(([i, j]) => ['matched', (sure.get(`${i}-${j}`) ?? 0).toFixed(2), ...a.table.rows[i]!, ...b.table.rows[j]!]), ...onlyA.map((i) => ['only A', '', ...a.table.rows[i]!, ...blank(b.table)]), ...onlyB.map((j) => ['only B', '', ...blank(a.table), ...b.table.rows[j]!])])
  }
  return (
    <div>
      <header>
        <div className="bar"><strong>Huni Catalog</strong><button className="link" lang={t.switchTo} onClick={() => setLang(t.switchTo)}>{t.switch}</button></div>
        <h1>{t.title}</h1><p className="lead">{t.lead}</p>
        <div className="books">{(['a', 'b'] as const).map((s) => books && <BookBox key={s} side={s} book={books[s]} t={t} onFile={(f) => void open(s, f)} onColumns={(columns) => setBooks({ ...books, [s]: { ...books[s], columns } })} />)}</div>
        {problem && <p role="alert" className="problem">{t.problem}</p>}
      </header>
      <main>
        {!done && <p role="status" className="quiet">{t.working}</p>}
        {done && goods && <>
          {!links.length && <p className="quiet">{t.nothing}</p>}
          {(['sure', 'check', 'weak'] as const).map((z) => { const list = links.filter((l) => zoneOf(done.links.find((o) => o.a === l.a)!.score) === z); return list.length > 0 && <section key={z} aria-label={t.zones[z]}>
            <div className="head"><h2>{t.zones[z]} <span>{t.n(list.length)}</span></h2>{z === 'sure' && list.some((l) => !choice.has(l.a)) && <button onClick={() => list.forEach((l) => { if (!choice.has(l.a)) set(l.a, l.b) })}>{t.allSure}</button>}</div>
            {t.hints[z] && <p className="quiet">{t.hints[z]}</p>}
            <ul>{list.slice(0, 200).map((l) => <Pair key={l.a} a={goods.a[l.a]!} b={goods.b[l.b]!} score={l.score} state={choice.get(l.a)} others={done.others.get(l.a)!} goods={goods.b} chosen={l.b} t={t} onSet={(yes) => set(l.a, yes === null ? null : yes ? l.b : -1)} onSwap={(b) => { setSwap(new Map(swap).set(l.a, b)); set(l.a, null) }} />)}</ul>
          </section> })}
          <section className="end"><h2>{t.count(t.n(accepted.length), t.n(links.length))}</h2><p className="quiet">{t.only('A', t.n(onlyA.length))}. {t.only('B', t.n(onlyB.length))}. {t.saveHint}</p><button className="solid" onClick={csv}>{t.save}</button></section>
        </>}
        <footer><p>{t.limit}</p><p>{t.private} <button className="link" onClick={() => void load()}>{t.sample}</button></p><a href="https://github.com/huvimal/Huni-Catalog-AI">{t.code}</a></footer>
      </main>
    </div>
  )
}

function BookBox({ side, book, t, onFile, onColumns }: { side: Side; book: Book; t: T; onFile: (f?: File) => void; onColumns: (c: Columns) => void }) {
  const input = useRef<HTMLInputElement>(null)
  return <section aria-label={t[side]} className={`book ${side}`} onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); onFile(e.dataTransfer.files[0]) }}>
    <h2>{t[side]}</h2><p><b>{book.table.name}</b> {t.items(t.n(book.table.rows.length))}</p>
    <div className="cols">{(['name', 'price'] as const).map((k) => <label key={k}>{t[k]}<select value={book.columns[k]} onChange={(e) => onColumns({ ...book.columns, [k]: e.target.value })}>{k === 'price' && <option value="">{t.none}</option>}{book.table.columns.map((c) => <option key={c}>{c}</option>)}</select></label>)}<button onClick={() => input.current!.click()} title={t.kinds}>{t.open}</button></div>
    <input ref={input} data-testid={side} type="file" hidden accept=".csv,.tsv,.json,.jsonl" onChange={(e) => { onFile(e.target.files?.[0]); e.target.value = '' }} />
  </section>
}

/** Two price tags on one string. The string is cut when the products differ. */
function Pair({ a, b, score, state, others, goods, chosen, t, onSet, onSwap }: { a: Product; b: Product; score: number; state: number | undefined; others: Done['links']; goods: Product[]; chosen: number; t: T; onSet: (yes: boolean | null) => void; onSwap: (b: number) => void }) {
  const gap = a.price && b.price ? b.price / a.price - 1 : null, mark = state === undefined ? '' : state < 0 ? ' no' : ' yes'
  return <li className={`pair${mark}`}>
    <Tag p={a} t={t} side="a" />
    <div className="string"><svg viewBox="0 0 100 24" preserveAspectRatio="none" aria-hidden="true">{state === -1 ? <path d="M0 12C15 12 28 20 40 23M60 23C72 20 85 12 100 12" /> : <path d={state === undefined ? 'M0 12C30 24 70 24 100 12' : 'M0 12H100'} />}</svg><p>{t.sureness(t.p(score))}{' '}<br />{gap !== null && (Math.abs(gap) < 0.005 ? t.equal : gap < 0 ? t.cheaper(t.p(-gap)) : t.dearer(t.p(gap)))}</p></div>
    <Tag p={b} t={t} side="b" />
    <div className="acts">{state === undefined ? <><button className="solid" onClick={() => onSet(true)}>{t.yes}</button><button onClick={() => onSet(false)}>{t.no}</button></> : <button className="link" onClick={() => onSet(null)}>{t.undo}</button>}
      {others.length > 1 && state !== chosen && <label>{t.instead}<select value={chosen} onChange={(e) => onSwap(+e.target.value)}>{others.map((o) => <option key={o.b} value={o.b}>{goods[o.b]!.name}</option>)}</select></label>}</div>
  </li>
}
const Tag = ({ p, t, side }: { p: Product; t: T; side: Side }) => <div className={`tag ${side}`}><p>{p.name}</p>{p.price && <b>{t.money(p.price)}</b>}</div>
