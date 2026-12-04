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
  plugins: [react(), tailwindcss()],
  server: { proxy: simulationProxy },
  preview: { proxy: simulationProxy },
})
