import { spawn, spawnSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const repoRoot = path.resolve(__dirname, '..')
const appPath = path.join(repoRoot, 'traffic_dashboard', 'app.py')
const mode = process.argv[2] ?? 'simulation'

function findStreamlitPython() {
  const candidates = []
  if (process.env.PYTHON) candidates.push(process.env.PYTHON)
  if (process.platform === 'win32' && process.env.LOCALAPPDATA) {
    const pyBase = path.join(process.env.LOCALAPPDATA, 'Python')
    candidates.push(path.join(pyBase, 'bin', 'python.exe'))
    if (fs.existsSync(pyBase)) {
      for (const entry of fs.readdirSync(pyBase)) {
        const exe = path.join(pyBase, entry, 'python.exe')
        if (fs.existsSync(exe)) candidates.push(exe)
      }
    }
  }
  candidates.push('python3', 'python', 'py')

  for (const exe of candidates) {
    const res = spawnSync(exe, ['-c', 'import streamlit'], { stdio: 'ignore' })
    if (res.status === 0) return exe
  }
  return null
}

const py = findStreamlitPython()
if (!py) {
  console.error(
    'Could not find a Python interpreter with Streamlit installed.\n' +
      'Install dependencies with: python -m pip install -r traffic_dashboard/requirements.txt',
  )
  process.exit(1)
}

const children = []

const stArgs = [
  '-m',
  'streamlit',
  'run',
  appPath,
  '--server.port',
  '8503',
  '--server.address',
  '127.0.0.1',
  '--server.baseUrlPath',
  'simulation',
  '--server.headless',
  'true',
]

console.log(`[simulation] Starting Streamlit on http://127.0.0.1:8503/simulation using ${py}`)
const stProc = spawn(py, stArgs, { cwd: repoRoot, stdio: 'inherit' })
children.push(stProc)

if (mode === 'all') {
  const viteBin = path.join(repoRoot, 'node_modules', 'vite', 'bin', 'vite.js')
  console.log('[web] Starting Vite dev server (proxies /simulation/ -> 127.0.0.1:8503)')
  const viteProc = spawn(process.execPath, [viteBin], { cwd: repoRoot, stdio: 'inherit' })
  children.push(viteProc)
}

function shutdown(signal) {
  for (const child of children) {
    if (!child.killed) child.kill(signal)
  }
}

process.on('SIGINT', () => shutdown('SIGINT'))
process.on('SIGTERM', () => shutdown('SIGTERM'))

for (const child of children) {
  child.on('exit', (code) => {
    shutdown('SIGTERM')
    process.exit(code ?? 0)
  })
}
