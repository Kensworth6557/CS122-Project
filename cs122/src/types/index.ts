/** Direction a piece of news or information points to. */
export type Sentiment = 'bullish' | 'bearish' | 'neutral'

/** Suggested action for a stock, based on its score. */
export type Recommendation = 'buy' | 'hold' | 'sell'

export interface Takeaway {
  id: string
  headline: string
  whyItMatters: string
  sentiment: Sentiment
  tickers: string[]
}

export interface Briefing {
  /** ISO date, YYYY-MM-DD */
  date: string
  summary: string
  takeaways: Takeaway[]
}

export interface MarketSentiment {
  overall: Sentiment
  /** Number of today's stories in each category */
  counts: Record<Sentiment, number>
}

export interface NewsItem {
  id: string
  title: string
  source: string
  /** ISO date, YYYY-MM-DD */
  publishedAt: string
  sentiment: Sentiment
  url?: string
}

export interface StockMetrics {
  valuation: { peRatio: number; priceToSales: number }
  /** Fractions: 0.25 means 25% */
  profitability: { grossMargin: number; netMargin: number }
  /** Fraction: 0.25 means 25% */
  revenueGrowth: { yearOverYear: number }
  risk: { beta: number; debtToEquity: number }
}

export interface Stock {
  ticker: string
  name: string
  price: number
  /** Percent change today: 1.5 means +1.5% */
  changePercent: number
  metrics: StockMetrics
  /** 0-100, computed by the backend */
  score: number
  recommendation: Recommendation
  news: NewsItem[]
}
