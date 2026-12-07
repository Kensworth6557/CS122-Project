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
  /** The original article */
  url?: string | null
}

export interface Sp500Section {
  /** null when there are no scored stories today */
  sentiment: Sentiment | null
  news: NewsItem[]
}

export interface Briefing {
  /** ISO date, YYYY-MM-DD */
  date: string
  summary: string
  takeaways: Takeaway[]
  /** null when the S&P 500 news could not be loaded */
  sp500: Sp500Section | null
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
  url?: string | null
}

/** Any value the data source did not provide is null. */
export interface StockMetrics {
  valuation: { peRatio: number | null; priceToSales: number | null }
  /** Fractions: 0.25 means 25% */
  profitability: { grossMargin: number | null; netMargin: number | null }
  /** Fraction: 0.25 means 25% */
  revenueGrowth: { yearOverYear: number | null }
  risk: { beta: number | null; debtToEquity: number | null }
}

export interface Stock {
  ticker: string
  name: string
  price: number | null
  /** Percent change today: 1.5 means +1.5% */
  changePercent: number | null
  metrics: StockMetrics
  /** 0-100, computed by the backend; null when there is not enough data */
  score: number | null
  recommendation: Recommendation | null
  news: NewsItem[]
}

export interface PricePoint {
  /** ISO date, YYYY-MM-DD */
  date: string
  close: number
}

export interface PriceHistory {
  ticker: string
  /** Daily closes, oldest first, about 5 years */
  points: PricePoint[]
}
