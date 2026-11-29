// Captura pantallas de la consola de AWS y de la aplicación con Playwright.
// Uso (desde la raíz): ACCOUNT_ID=<12 dígitos> node scripts/capturas_aws.mjs
// 1. Abre Microsoft Edge visible (Chromium). La persona responsable inicia sesión en AWS (incluido MFA).
// 2. Queda a la espera de trabajos JSON en .local/cola/ y guarda los PNG en docs/evidencias/aws/capturas/.
// Un trabajo: {"name":"rds","url":"https://...","wait_ms":8000,"click":["Configuración"],"scrollY":600,"full":false}
// El trabajo {"name":"_fin","url":"about:blank"} cierra el navegador. No guarda credenciales en el repositorio.
// El ID de la cuenta se muestra a propósito (decisión del equipo para el reporte). Un trabajo con "ocultar_cuenta":true lo enmascara.
import { createRequire } from 'node:module'
import fs from 'node:fs'
import path from 'node:path'
const { chromium } = createRequire(path.resolve(import.meta.dirname, '..', 'frontend', 'package.json'))('@playwright/test')

const raiz = path.resolve(import.meta.dirname, '..')
const cola = path.join(raiz, '.local', 'cola')
const salida = path.join(raiz, 'docs', 'evidencias', 'aws', 'capturas')
const cuenta = process.env.ACCOUNT_ID ?? ''
fs.mkdirSync(cola, { recursive: true })
fs.mkdirSync(salida, { recursive: true })

const contexto = await chromium.launchPersistentContext(path.join(raiz, '.local', 'pw-perfil'), {
  channel: 'msedge',
  headless: false,
  viewport: { width: 1440, height: 900 },
  locale: 'es-MX',
})
const pagina = contexto.pages()[0] ?? (await contexto.newPage())
await pagina.goto('https://console.aws.amazon.com/')
console.log('LISTO: inicia sesión en la ventana de Edge. Esperando la consola…')

const esperar = (ms) => new Promise((r) => setTimeout(r, ms))

async function ocultarCuenta() {
  if (!/^\d{12}$/.test(cuenta)) return
  await pagina.evaluate((id) => {
    const parcial = new RegExp(id.slice(0, 4) + '\\d*…', 'g')
    const recorrer = (nodo) => {
      const walker = document.createTreeWalker(nodo, NodeFilter.SHOW_TEXT)
      for (let t = walker.nextNode(); t; t = walker.nextNode()) {
        if (t.nodeValue.includes(id) || parcial.test(t.nodeValue)) {
          t.nodeValue = t.nodeValue.split(id).join('************').replace(parcial, '****…')
        }
      }
      nodo.querySelectorAll?.('*').forEach((el) => el.shadowRoot && recorrer(el.shadowRoot))
    }
    recorrer(document.body)
    document.querySelectorAll('input,textarea').forEach((el) => {
      if (el.value?.includes(id)) el.value = el.value.split(id).join('************')
    })
  }, cuenta)
}

async function cerrarAvisos() {
  await pagina.keyboard.press('Escape').catch(() => {})
  for (const boton of await pagina.locator('button[aria-label="Cerrar"], button[aria-label="Close"], button[aria-label="Descartar"]').all()) {
    await boton.click({ timeout: 1000 }).catch(() => {})
  }
}

for (;;) {
  const trabajos = fs.readdirSync(cola).filter((f) => f.endsWith('.json')).sort()
  for (const archivo of trabajos) {
    const ruta = path.join(cola, archivo)
    if (!fs.existsSync(ruta)) continue
    const trabajo = JSON.parse(fs.readFileSync(ruta, 'utf8'))
    fs.renameSync(ruta, ruta + '.hecho')
    if (trabajo.name === '_fin') {
      await contexto.close()
      console.log('FIN')
      process.exit(0)
    }
    try {
      await pagina.goto(trabajo.url, { waitUntil: 'domcontentloaded', timeout: 60000 })
      await pagina.waitForLoadState('networkidle', { timeout: 30000 }).catch(() => {})
      await esperar(trabajo.wait_ms ?? 6000)
      await cerrarAvisos()
      for (const nombre of trabajo.click ?? []) {
        await pagina.getByRole('tab', { name: nombre }).first().click({ timeout: 8000 })
        await esperar(2500)
      }
      if (trabajo.scrollY) {
        await pagina.mouse.move(800, 500)
        await pagina.mouse.wheel(0, trabajo.scrollY)
        await esperar(1500)
      }
      // El ID de cuenta se muestra por decisión de la persona responsable; ocultar_cuenta=true lo enmascara.
      if (trabajo.ocultar_cuenta) await ocultarCuenta()
      const mascaras = (trabajo.mask ?? []).map((s) => pagina.locator(s))
      await pagina.screenshot({
        path: path.join(salida, `${trabajo.name}.png`),
        fullPage: Boolean(trabajo.full),
        mask: mascaras,
        maskColor: '#000000',
      })
      console.log('OK', trabajo.name, '→', pagina.url().split('?')[0])
    } catch (error) {
      console.log('ERROR', trabajo.name, String(error.message).split('\n')[0])
    }
  }
  await esperar(1500)
}
