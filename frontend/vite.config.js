import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// Backend-adres voor de dev-proxy (in Docker: http://backend:8000)
const API_TARGET = process.env.API_TARGET || 'http://127.0.0.1:8000'

// Kleine plugin: toont een ASCII-banner boven de standaard Vite-URL's
function banner() {
  const g = (t) => `\x1b[32m${t}\x1b[0m`
  const d = (t) => `\x1b[2m${t}\x1b[0m`
  const art = String.raw`
    ____  _____ _____ _   _ _______
   / __ \/ ____|_   _| \ | |__   __|
  | |  | | (___   | | |  \| |  | |
  | |  | |\___ \  | | | . ${'`'} |  | |
  | |__| |____) |_| |_| |\  |  | |
   \____/|_____/|_____|_| \_|  |_|`
  return {
    name: 'osint-banner',
    configureServer(server) {
      const printUrls = server.printUrls
      server.printUrls = () => {
        console.log(g(art))
        console.log(`   \x1b[1mD A S H B O A R D\x1b[0m${d('   ::  frontend  ::  React + Vite')}`)
        console.log(d(`\n   /api  ->  ${API_TARGET}`))
        printUrls()
      }
    },
  }
}

export default defineConfig({
  plugins: [react(), tailwindcss(), banner()],
  server: {
    // Alle /api-calls gaan naar FastAPI: geen CORS-gedoe tijdens development
    proxy: { '/api': { target: API_TARGET, changeOrigin: true } },
  },
})
