import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, type Plugin, type ProxyOptions } from 'vite'

const STREAMLIT_TARGET = process.env.STREAMLIT_URL ?? 'http://127.0.0.1:8503'

const simulationProxy: Record<string, ProxyOptions> = {
  '/simulation/': {
    target: STREAMLIT_TARGET,
    changeOrigin: false,
    ws: true,
  },
}

/**
 * Redirect bare `/simulation` (without trailing slash) to canonical `/simulation/`
 * on the same origin before Vite's SPA fallback handles it.
 */
function simulationCanonicalRedirect(): Plugin {
  const middleware = (
    req: { url?: string },
    res: { statusCode: number; setHeader: (name: string, value: string) => void; end: () => void },
    next: () => void,
  ) => {
    const url = req.url ?? ''
    if (url === '/simulation' || url.startsWith('/simulation?')) {
      const query = url.slice('/simulation'.length)
      res.statusCode = 301
      res.setHeader('Location', `/simulation/${query}`)
      res.end()
      return
    }
    next()
  }

  return {
    name: 'simulation-canonical-redirect',
    configureServer(server) {
      server.middlewares.use(middleware)
    },
    configurePreviewServer(server) {
      server.middlewares.use(middleware)
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [simulationCanonicalRedirect(), react(), tailwindcss()],
  server: {
    proxy: simulationProxy,
  },
  preview: {
    proxy: simulationProxy,
  },
})
