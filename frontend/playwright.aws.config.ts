import { defineConfig } from '@playwright/test'

// Ejecuta las pruebas de navegador contra un despliegue real con el Edge del sistema.
// TECNO_BASE_URL=https://<cloudfront> DEMO_PASSWORD=... TECNO_EVIDENCE_DIR=... npx playwright test -c playwright.aws.config.ts
export default defineConfig({
  testDir: './tests/e2e',
  workers: 1,
  timeout: 90_000,
  use: { baseURL: process.env.TECNO_BASE_URL, channel: 'msedge', trace: 'retain-on-failure' },
  projects: [{ name: 'edge', use: { viewport: { width: 1440, height: 950 } } }],
})
