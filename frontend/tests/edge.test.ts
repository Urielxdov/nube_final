import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import { describe, expect, it } from 'vitest'

function rewrite(script: string, uri: string) {
  const file = new URL('../../infra/' + script + '.js', import.meta.url)
  const handler = runInNewContext(readFileSync(file, 'utf8') + '\nhandler')
  return handler({ request: { uri } }) as { uri?: string; statusCode?: number }
}

describe('Comportamientos CloudFront', () => {
  it('conserva API y assets al reescribir rutas profundas de la SPA', () => {
    expect(rewrite('spa', '/pedidos/123').uri).toBe('/index.html')
    expect(rewrite('spa', '/admin/productos').uri).toBe('/index.html')
    expect(rewrite('spa', '/api/pedidos/123').uri).toBe('/api/pedidos/123')
    expect(rewrite('spa', '/assets/main.js').uri).toBe('/assets/main.js')
  })

  it('limita las imágenes públicas al formato de clave de miniaturas', () => {
    const name = 'a'.repeat(32) + '-' + 'b'.repeat(24) + '.webp'
    expect(rewrite('images', '/imagenes/' + name).uri).toBe('/productos/miniaturas/' + name)
    expect(rewrite('images', '/imagenes/productos/originales/foto.png').statusCode).toBe(404)
  })
})
