export interface Table { name: string; columns: string[]; rows: string[][] }
export class TableError extends Error {}

/** Reads CSV, TSV and semicolon files, JSON arrays, JSON lines, and plain text with one item a line. */
export function parseTable(text: string, name: string): Table {
  const body = text.replace(/^\ufeff/, ''), base = name.replace(/\.[^.]+$/, '')
  if (!body.trim() || body.slice(0, 2000).includes('\0')) throw new TableError('empty')
  const table = /^\s*[[{]/.test(body) ? json(body) : /\.txt$/i.test(name) ? { columns: ['text'], rows: body.split(/\r?\n/).filter((l) => l.trim()).map((l) => [l]) } : csv(body)
  if (!table.rows.length) throw new TableError('empty')
  return { name: base, ...table }
}

function json(text: string): Omit<Table, 'name'> {
  let items: unknown[]
  try { const v: unknown = JSON.parse(text); items = Array.isArray(v) ? v : [v] } catch {
    try { items = text.split(/\r?\n/).filter((l) => l.trim()).map((l) => JSON.parse(l) as unknown) } catch { throw new TableError('json') }
  }
  const objects = items.filter((x): x is Record<string, unknown> => !!x && typeof x === 'object' && !Array.isArray(x)), columns = [...new Set(objects.flatMap((o) => Object.keys(o)))]
  return { columns, rows: objects.map((o) => columns.map((c) => { const v = o[c]; return v === null || v === undefined ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v) })) }
}

function csv(text: string): Omit<Table, 'name'> {
  const first = text.slice(0, text.search(/\r?\n|$/)), sign = [',', ';', '\t', '|'].map((s) => ({ s, n: first.split(s).length })).sort((a, b) => b.n - a.n)[0]!.s
  const rows: string[][] = [[]]
  let cell = '', quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]!
    if (quoted) { if (c !== '"') cell += c; else if (text[i + 1] === '"') { cell += c; i++ } else quoted = false }
    else if (c === '"' && !cell) quoted = true
    else if (c === sign) { rows.at(-1)!.push(cell); cell = '' }
    else if (c === '\n') { rows.at(-1)!.push(cell.replace(/\r$/, '')); cell = ''; rows.push([]) }
    else cell += c
  }
  rows.at(-1)!.push(cell.replace(/\r$/, ''))
  const [columns, ...body] = rows.filter((r) => r.some((x) => x.trim()))
  return { columns: (columns ?? []).map((c, i) => c.trim() || `column ${i + 1}`), rows: body.map((r) => columns!.map((_, i) => r[i] ?? '')) }
}

/** Spreadsheets run cells that start with = + - @, so text like that gets a leading apostrophe. Plain numbers stay as they are. */
const cell = (v: string | number) => { const s = String(v); return `"${(/^[=+\-@\t\r]/.test(s) && !/^-?\d+(?:\.\d+)?$/.test(s) ? `'${s}` : s).replace(/"/g, '""')}"` }
export function save(name: string, rows: (string | number)[][]) {
  const url = URL.createObjectURL(new Blob(['\ufeff' + rows.map((r) => r.map(cell).join(',')).join('\r\n') + '\r\n'], { type: 'text/csv' })), a = document.createElement('a')
  a.href = url; a.download = name; a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
