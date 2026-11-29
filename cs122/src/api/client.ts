// The only place the UI gets data from. To connect the backend, replace the
// bodies of these functions with fetch() calls and keep the signatures.
import type { Briefing, MarketSentiment, Stock } from '../types'
import { mockBriefing, mockMarketSentiment, mockStocks } from './mockData'

export async function getBriefing(): Promise<Briefing> {
  return mockBriefing
}

export async function getMarketSentiment(): Promise<MarketSentiment> {
  return mockMarketSentiment
}

/** Resolves to null when the ticker is unknown. */
export async function getStock(ticker: string): Promise<Stock | null> {
  return Object.hasOwn(mockStocks, ticker) ? mockStocks[ticker] : null
}
