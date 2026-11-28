import { randomUUID } from 'node:crypto'
import { mkdir } from 'node:fs/promises'
import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const password = process.env.DEMO_PASSWORD ?? ''
const evidence = process.env.TECNO_EVIDENCE_DIR

async function screenshot(page: Page, name: string) {
  if (!evidence) return
  await mkdir(evidence, { recursive: true })
  await page.screenshot({ path: join(evidence, name + '.png') })
}

async function search(page: Page, value: string) {
  await page.getByRole('searchbox', { name: 'Buscar productos' }).fill(value)
  await page.getByRole('button', { name: 'Buscar', exact: true }).click()
}

async function login(page: Page, role: string) {
  await page.getByRole('link', { name: 'Entrar' }).click()
  await page.getByLabel('Correo electrónico').fill(role + '@example.com')
  await page.getByLabel('Contraseña').fill(password)
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('button', { name: 'Cerrar sesión' })).toBeVisible()
}

test('consulta por producto y sucursal en móvil', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await expect(page.getByText('200 productos')).toBeVisible()
  await screenshot(page, 'catalogo-movil')
  await page.getByRole('button', { name: 'Audio' }).click()
  await expect(page.getByRole('button', { name: 'Audio' })).toHaveAttribute('aria-pressed', 'true')
  await search(page, 'TEC-0003')
  await page.getByRole('link', { name: 'Audífonos Bluetooth Serie 102', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Disponibilidad por sucursal' })).toBeVisible()
  await expect(page.getByText('León Centro')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})

test('registro, pedido e historial mediante la API', async ({ page }) => {
  const email = `prueba-${randomUUID()}@example.com`
  const pass = 'Temporal!2026Valid'
  await page.goto('/')
  await page.getByRole('link', { name: 'Entrar' }).click()
  await page.getByRole('button', { name: 'Crear cuenta' }).click()
  await page.getByLabel('Nombre').fill('Cliente de prueba')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill(pass)
  await page.getByRole('button', { name: 'Registrarme' }).click()
  await expect(page.getByRole('status')).toContainText('Ya puedes intentar iniciar sesión')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill(pass)
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('button', { name: 'Cerrar sesión' })).toBeVisible()
  await search(page, 'TEC-0001')
  await page.getByRole('link', { name: 'Laptop Serie 100', exact: true }).click()
  await page.getByRole('button', { name: 'Agregar al carrito' }).click()
  await page.getByRole('link', { name: 'Ver carrito' }).click()
  await page.getByRole('combobox', { name: 'Sucursal', exact: true }).selectOption('1')
  await page.getByRole('button', { name: 'Confirmar pedido' }).click()
  await expect(page.getByRole('heading', { name: /Pedido #\d+/ })).toBeVisible()
  await expect(page.getByText('confirmado')).toBeVisible()
  await screenshot(page, 'pedido-confirmado')
  await page.getByRole('link', { name: 'Todos los pedidos' }).click()
  await expect(page.getByRole('row')).toHaveCount(2)
})

test('admin carga un original, obtiene miniatura y consulta tablero', async ({ page }) => {
  expect(password, 'Define DEMO_PASSWORD para las pruebas de navegador.').not.toBe('')
  await page.setViewportSize({ width: 1440, height: 950 })
  await page.goto('/')
  await expect(page.getByText('200 productos')).toBeVisible()
  await screenshot(page, 'catalogo-escritorio')
  await login(page, 'admin')
  await page.getByRole('link', { name: 'Productos', exact: true }).click()
  await page.getByRole('searchbox').fill('TEC-0001')
  await page.getByRole('button', { name: 'Imagen de Laptop Serie 100' }).click()
  const invalid = { name: 'demo.png', mimeType: 'image/png', buffer: Buffer.from('texto') }
  await page.getByLabel('Archivo de imagen').setInputFiles(invalid)
  await page.getByRole('button', { name: 'Subir imagen' }).click()
  await expect(page.getByRole('alert')).toContainText('JPEG, PNG o WebP válida')
  await page.getByLabel('Archivo de imagen').setInputFiles('src/assets/tecnologia.png')
  await page.getByRole('button', { name: 'Subir imagen' }).click()
  await expect(page.getByText('Imagen asociada al producto.')).toBeVisible()
  await page.getByRole('link', { name: 'Catálogo' }).click()
  await search(page, 'TEC-0001')
  await page.getByRole('link', { name: 'Laptop Serie 100', exact: true }).click()
  await expect(page.getByRole('img', { name: 'Laptop Serie 100' })).toHaveAttribute('src', /\/imagenes\/.+\.webp/)
  await expect.poll(() => page.getByRole('img', { name: 'Laptop Serie 100' })
    .evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(0)
  await screenshot(page, 'miniatura-catalogo')
  await page.getByRole('link', { name: 'Tablero', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Ventas diarias' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Existencias menores a 5' })).toBeVisible()
  await screenshot(page, 'tablero-gerencial')
})
