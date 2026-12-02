import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'
import { accountApi } from './server/accounts.js'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss(), {
    name: 'local-account-api',
    configureServer(server) { server.middlewares.use(accountApi()) },
    configurePreviewServer(server) { server.middlewares.use(accountApi()) },
  }],
})
