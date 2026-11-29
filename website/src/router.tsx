import { useEffect } from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { PageShell } from './components/layout/PageShell'
import { Home } from './pages/Home'
import { NotFound } from './pages/NotFound'
import { Project } from './pages/Project'
import { RouteError } from './pages/RouteError'
import { Simulation } from './pages/Simulation'
import { Team } from './pages/Team'

/** Performs a full document navigation to `/simulation/` so the reverse proxy serves Streamlit. */
function SimulationRedirect() {
  useEffect(() => {
    window.location.replace('/simulation/')
  }, [])
  return <Simulation />
}

export const router = createBrowserRouter([
  {
    element: <PageShell />,
    errorElement: <RouteError />,
    children: [
      { index: true, element: <Home /> },
      { path: 'project', element: <Project /> },
      { path: 'team', element: <Team /> },
      // Fallback only reached if static dist/ is served without the /simulation/ reverse proxy.
      { path: 'simulation', element: <Simulation /> },

      // Common aliases redirect to their canonical routes.
      { path: 'home', element: <Navigate to="/" replace /> },
      { path: 'index.html', element: <Navigate to="/" replace /> },
      { path: 'about', element: <Navigate to="/project" replace /> },
      { path: 'architecture', element: <Navigate to="/project" replace /> },
      { path: 'dashboard', element: <SimulationRedirect /> },

      { path: '*', element: <NotFound /> },
    ],
  },
])
