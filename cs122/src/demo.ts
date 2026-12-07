// Demo mode: the backend serves a saved snapshot of real market data (the
// close on Friday, Dec 4, 2026) instead of calling the real APIs. It is on by default; the switch is in the header,
// and the choice is kept in this browser.

const STORAGE_KEY = 'wallstreet-brief:demo-mode'

/** Must match COMPANIES in backend/demo/data.py. */
export const DEMO_TICKERS = ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'TSLA']

/** Starting watchlist in demo mode, so the dashboard has something to show. */
export const DEMO_WATCHLIST = ['AAPL', 'NVDA', 'TSLA']

/** Demo mode is on unless this browser has switched it off. */
function readStored(): boolean {
  try {
    return localStorage.getItem(STORAGE_KEY) !== 'off'
  } catch {
    return true
  }
}

let demoMode = readStored()

export function isDemoMode(): boolean {
  return demoMode
}

export function setDemoMode(on: boolean): void {
  demoMode = on
  try {
    localStorage.setItem(STORAGE_KEY, on ? 'on' : 'off')
  } catch {
    // Storage unavailable: the choice lasts until the page is reloaded.
  }
}
