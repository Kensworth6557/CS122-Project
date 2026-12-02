// Made-up sample values for building the UI. None of this is real market data.
import type { Briefing, MarketSentiment, Stock } from '../types'

export const mockBriefing: Briefing = {
  date: '2026-11-29',
  summary:
    'Sample summary: this paragraph will recap the biggest takeaways in the financial world for the day, written from the articles the backend collects.',
  takeaways: [
    {
      id: 't1',
      headline: 'Sample: chip demand outlook raised',
      whyItMatters:
        'Stronger expected demand could lift revenue for semiconductor and hardware companies.',
      sentiment: 'bullish',
      tickers: ['AAPL', 'MSFT'],
    },
    {
      id: 't2',
      headline: 'Sample: automaker reports softer deliveries',
      whyItMatters: 'Slower sales may pressure margins if price cuts follow.',
      sentiment: 'bearish',
      tickers: ['TSLA'],
    },
    {
      id: 't3',
      headline: 'Sample: central bank leaves rates unchanged',
      whyItMatters:
        'The decision was expected, so markets had mostly priced it in.',
      sentiment: 'neutral',
      tickers: [],
    },
  ],
}

export const mockMarketSentiment: MarketSentiment = {
  overall: 'neutral',
  counts: { bullish: 12, bearish: 9, neutral: 15 },
}

export const mockStocks: Record<string, Stock> = {
  AAPL: {
    ticker: 'AAPL',
    name: 'Apple Inc.',
    price: 200,
    changePercent: 0.8,
    metrics: {
      valuation: { peRatio: 30, priceToSales: 7.5 },
      profitability: { grossMargin: 0.45, netMargin: 0.25 },
      revenueGrowth: { yearOverYear: 0.06 },
      risk: { beta: 1.2, debtToEquity: 1.5 },
    },
    score: 68,
    recommendation: 'hold',
    news: [
      {
        id: 'aapl-1',
        title: 'Sample headline: services revenue grows',
        source: 'Sample Wire',
        publishedAt: '2026-11-29',
        sentiment: 'bullish',
      },
    ],
  },
  MSFT: {
    ticker: 'MSFT',
    name: 'Microsoft Corporation',
    price: 400,
    changePercent: 1.4,
    metrics: {
      valuation: { peRatio: 33, priceToSales: 11 },
      profitability: { grossMargin: 0.69, netMargin: 0.35 },
      revenueGrowth: { yearOverYear: 0.15 },
      risk: { beta: 0.9, debtToEquity: 0.3 },
    },
    score: 81,
    recommendation: 'buy',
    news: [
      {
        id: 'msft-1',
        title: 'Sample headline: cloud demand stays strong',
        source: 'Sample Wire',
        publishedAt: '2026-11-29',
        sentiment: 'bullish',
      },
    ],
  },
  TSLA: {
    ticker: 'TSLA',
    name: 'Tesla, Inc.',
    price: 250,
    changePercent: -2.1,
    metrics: {
      valuation: { peRatio: 70, priceToSales: 8 },
      profitability: { grossMargin: 0.18, netMargin: 0.07 },
      revenueGrowth: { yearOverYear: -0.02 },
      risk: { beta: 2.1, debtToEquity: 0.2 },
    },
    score: 38,
    recommendation: 'sell',
    news: [
      {
        id: 'tsla-1',
        title: 'Sample headline: deliveries miss estimates',
        source: 'Sample Wire',
        publishedAt: '2026-11-29',
        sentiment: 'bearish',
      },
    ],
  },
}
