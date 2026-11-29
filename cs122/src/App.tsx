import { Route, Routes } from 'react-router'
import Layout from './components/Layout'
import BriefingPage from './pages/BriefingPage'
import DashboardPage from './pages/DashboardPage'
import NotFoundPage from './pages/NotFoundPage'
import StockPage from './pages/StockPage'
import WatchlistPage from './pages/WatchlistPage'
import './App.css'

function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<DashboardPage />} />
        <Route path="briefing" element={<BriefingPage />} />
        <Route path="stocks/:ticker" element={<StockPage />} />
        <Route path="watchlist" element={<WatchlistPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default App
