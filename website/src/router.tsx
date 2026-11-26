import { createBrowserRouter, Navigate } from 'react-router-dom'
import { PageShell } from './components/layout/PageShell'
import { Home } from './pages/Home'
import { NotFound } from './pages/NotFound'
import { Project } from './pages/Project'
import { RouteError } from './pages/RouteError'
import { Simulation } from './pages/Simulation'
import { Team } from './pages/Team'

export const router = createBrowserRouter([
  {
    element: <PageShell />,
    errorElement: <RouteError />,
    children: [
      { index: true, element: <Home /> },
      { path: 'project', element: <Project /> },
      { path: 'team', element: <Team /> },
      { path: 'simulation', element: <Simulation /> },

      // Common aliases redirect to their canonical routes.
      { path: 'home', element: <Navigate to="/" replace /> },
      { path: 'index.html', element: <Navigate to="/" replace /> },
      { path: 'about', element: <Navigate to="/project" replace /> },
      { path: 'architecture', element: <Navigate to="/project" replace /> },
      { path: 'dashboard', element: <Navigate to="/simulation" replace /> },

      { path: '*', element: <NotFound /> },
    ],
  },
])
