import { useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router'
import { isDemoMode, setDemoMode } from '../demo'
import SearchBar from './SearchBar'

export default function Layout() {
  const [demo, setDemo] = useState(isDemoMode)

  function toggleDemo(on: boolean) {
    setDemoMode(on)
    setDemo(on)
  }

  return (
    <>
      <header className="header">
        <Link to="/" className="brand">
          Wallstreet Brief
        </Link>
        <nav className="nav">
          <NavLink to="/" end>
            Dashboard
          </NavLink>
          <NavLink to="/briefing">Briefing</NavLink>
          <NavLink to="/watchlist">Watchlist</NavLink>
        </nav>
        <SearchBar />
        <label className="switch">
          <input
            type="checkbox"
            role="switch"
            checked={demo}
            onChange={(event) => toggleDemo(event.target.checked)}
          />
          Demo data
        </label>
      </header>
      {demo && (
        <p className="demo-banner" role="status">
          Demo mode: a saved snapshot of real market data from the close on
          Friday, Dec 4, 2026. Daily chart prices are simulated between real
          reference prices, and news sentiment is estimated. No APIs are
          called.
        </p>
      )}
      {/* The key remounts the page on a switch, so everything reloads in the new mode. */}
      <main className="main" key={demo ? 'demo' : 'live'}>
        <Outlet />
      </main>
    </>
  )
}
