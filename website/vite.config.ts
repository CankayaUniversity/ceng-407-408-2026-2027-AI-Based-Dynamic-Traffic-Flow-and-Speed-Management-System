import { readFile } from 'node:fs/promises'
import { join } from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, type ProxyOptions } from 'vite'

// The Streamlit dashboard (traffic_dashboard/, baseUrlPath "simulation", port 8503) is served on this origin at
// /simulation/. The path is forwarded unchanged and WebSockets (/simulation/_stcore/stream) are upgraded.
// changeOrigin stays false so the browser never sees the internal port; it always talks to this server.
const STREAMLIT_TARGET = process.env.STREAMLIT_URL ?? 'http://127.0.0.1:8503'

const simulationProxy: Record<string, ProxyOptions> = {
  '^/simulation(/.*)?$': { target: STREAMLIT_TARGET, ws: true, changeOrigin: false },
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    {
      name: 'sumo-replay-files',
      // Vite caches its public file list at startup. Streamlit publishes new
      // recordings while the dev server is running, including on the first visit.
      configureServer(server) {
        server.middlewares.use('/animations', async (req, res, next) => {
          const path = req.url?.split('?')[0] ?? ''
          const match = /^\/([a-zA-Z0-9][a-zA-Z0-9_.-]*)\/(meta\.json|network\.json|chunk_\d+\.bin)$/.exec(path)
          if (!match || (req.method !== 'GET' && req.method !== 'HEAD')) return next()
          try {
            const body = await readFile(join(server.config.publicDir, 'animations', match[1], match[2]))
            res.setHeader('Content-Type', path.endsWith('.json') ? 'application/json' : 'application/octet-stream')
            res.setHeader('Content-Length', body.byteLength)
            res.end(req.method === 'HEAD' ? undefined : body)
          } catch (err) {
            if ((err as NodeJS.ErrnoException).code !== 'ENOENT') return next(err)
            res.statusCode = 404
            res.end()
          }
        })
      },
    },
  ],
  server: {
    proxy: simulationProxy,
    // The read-only SUMO dataset and Python environment are not website assets.
    watch: { ignored: ['**/outputs/**', '**/.venv/**', '**/public/animations/**'] },
    fs: {
      deny: [
        '.env', '.env.*', '*.{crt,pem,key,p12,pfx,cer,der}', '.npmrc', '.yarnrc.yml', '**/.git/**',
        '**/outputs/**', '**/.venv/**',
      ],
    },
  },
  preview: { proxy: simulationProxy },
})
