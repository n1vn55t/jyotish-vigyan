import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Dev only: /api goes to the Node gateway, which is the only thing that talks to Python.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:3000' } },
})
