import { Link, NavLink, Outlet } from 'react-router'
import SearchBar from './SearchBar'

export default function Layout() {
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
      </header>
      <main className="main">
        <Outlet />
      </main>
    </>
  )
}
