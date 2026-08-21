import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// `base` only applies to builds so the dev server keeps serving from the root.
// GitHub Pages serves this project under /cloudvision-ai/.
export default defineConfig(({ command }) => ({
  plugins: [react()],
  base: command === 'build' ? '/cloudvision-ai/' : '/',
  server: { port: 4173, host: true },
}))
