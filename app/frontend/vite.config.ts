import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [vue()],
  // Margen para el navegador del refrigerador, que puede ir atrasado.
  build: { target: 'chrome76' },
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
