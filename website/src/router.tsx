import { createBrowserRouter, Navigate } from 'react-router-dom'
import { FullPageRedirect } from './components/FullPageRedirect'
import { PageShell } from './components/layout/PageShell'
import { simulationDashboardPath } from './data/siteConfig'
import { Home } from './pages/Home'
import { NotFound } from './pages/NotFound'
import { Project } from './pages/Project'
import { RouteError } from './pages/RouteError'
import { Team } from './pages/Team'

const simulationDashboard = <FullPageRedirect to={simulationDashboardPath} name="Eskişehir Road Simulation" />

export const router = createBrowserRouter([
  {
    element: <PageShell />,
    errorElement: <RouteError />,
    children: [
      { index: true, element: <Home /> },
      { path: 'project', element: <Project /> },
      { path: 'team', element: <Team /> },
      // /simulation/ is the Streamlit dashboard, routed by the dev proxy / reverse proxy before the SPA fallback.
      // React only renders this path if that routing is missing; the component then explains instead of looping.
      { path: 'simulation/*', element: simulationDashboard },

      // Common aliases redirect to their canonical routes.
      { path: 'home', element: <Navigate to="/" replace /> },
      { path: 'index.html', element: <Navigate to="/" replace /> },
      { path: 'about', element: <Navigate to="/project" replace /> },
      { path: 'architecture', element: <Navigate to="/project" replace /> },
      { path: 'dashboard', element: simulationDashboard },
      // The vehicle animation moved into the dashboard's Simulation Replay page.
      { path: 'animation', element: <FullPageRedirect to="/simulation/replay" name="Simulation Replay" /> },

      { path: '*', element: <NotFound /> },
    ],
  },
])
