import { describe, expect, it } from 'vitest'
import { dateTime, mxn, positivePage } from '../src/format'
import { query } from '../src/http'

describe('Catálogo y presentación', () => {
  it('acota parámetros inválidos', () => {
    expect(positivePage('-3')).toBe(1)
    expect(positivePage('1e2')).toBe(1)
    expect(positivePage('13')).toBe(13)
    expect(new URLSearchParams(query({ categoria: 'Cómputo', pagina: 2 })).get('categoria')).toBe('Cómputo')
  })
  it('usa pesos y horario de Ciudad de México', () => {
    expect(mxn('1234.50')).toBe('$1,234.50')
    expect(dateTime('2026-11-01T02:00:00Z')).toMatch(/31/)
  })
})
