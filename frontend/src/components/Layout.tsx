import { NavLink, Outlet } from 'react-router-dom'
import { useHealth } from '../hooks/useHealth'
import type { HealthHandle } from '../hooks/useHealth'
import { ServiceStatus } from './ServiceStatus'

const NAV = [
  { to: '/', label: 'Home', end: true },
  { to: '/analyse', label: 'Analyse' },
  { to: '/history', label: 'History' },
  { to: '/model', label: 'Model evaluation' },
  { to: '/about', label: 'About' },
]

export function Layout() {
  const health = useHealth()
  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
      <a
        href="#main"
        className="absolute left-2 top-2 -translate-y-20 rounded bg-white px-3 py-2 focus:translate-y-0"
      >
        Skip to main content
      </a>
      <header className="border-b border-slate-300 bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <span className="text-xl font-bold">JobShield</span>
          <nav aria-label="Main">
            <ul className="flex flex-wrap gap-1">
              {NAV.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) =>
                      `block rounded px-3 py-1.5 ${isActive ? 'bg-slate-900 text-white' : 'hover:bg-slate-100'}`
                    }
                  >
                    {item.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          <ServiceStatus handle={health} compact />
        </div>
      </header>
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-5xl flex-1 px-4 py-6">
        <Outlet context={health satisfies HealthHandle} />
      </main>
      <footer className="border-t border-slate-300 bg-white">
        <p className="mx-auto max-w-5xl px-4 py-3 text-sm text-slate-700">
          JobShield is a research prototype. It cannot verify an employer or an advertisement, and &quot;Not flagged&quot;
          does not mean an ad is safe. Everything runs on this computer.
        </p>
      </footer>
    </div>
  )
}
