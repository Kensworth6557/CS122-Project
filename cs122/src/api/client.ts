// The only place the UI gets data from. Requests go to /api, which the Vite
// dev server forwards to the FastAPI backend (see vite.config.ts).
import type {
  Briefing,
  MarketSentiment,
  PriceHistory,
  Stock,
} from '../types'
import { isDemoMode } from '../demo'

async function request(path: string): Promise<Response> {
  let response: Response
  try {
    // In demo mode the backend answers from a saved snapshot and calls no APIs.
    response = await fetch(path, {
      headers: isDemoMode() ? { 'X-Demo-Mode': '1' } : {},
    })
  } catch {
    throw new Error('Could not reach the server. Is the backend running?')
  }
  return response
}

async function getJson<T>(path: string): Promise<T> {
  const response = await request(path)
  if (!response.ok) throw new Error(`Request failed (${response.status})`)
  return response.json()
}

export function getBriefing(): Promise<Briefing> {
  return getJson('/api/briefing')
}

export function getMarketSentiment(): Promise<MarketSentiment> {
  return getJson('/api/market-sentiment')
}

/**
 * Resolves to null when the ticker is unknown. Pass includeNews = false when
 * the news isn't shown, which saves the backend a news lookup.
 */
export async function getStock(
  ticker: string,
  includeNews = true,
): Promise<Stock | null> {
  const query = includeNews ? '' : '?news=false'
  const response = await request(
    `/api/stocks/${encodeURIComponent(ticker)}${query}`,
  )
  if (response.status === 404) return null
  if (!response.ok) throw new Error(`Request failed (${response.status})`)
  return response.json()
}

/** About 5 years of daily closes. Resolves to null when there are none. */
export async function getPriceHistory(
  ticker: string,
): Promise<PriceHistory | null> {
  const response = await request(
    `/api/stocks/${encodeURIComponent(ticker)}/history`,
  )
  if (response.status === 404) return null
  if (!response.ok) throw new Error(`Request failed (${response.status})`)
  return response.json()
}
