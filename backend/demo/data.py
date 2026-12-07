"""Demo data: a snapshot of real market data from the close on Friday,
December 4, 2026, gathered by hand from public web pages so the app can be
presented without calling any API.
"""

from datetime import date

# The trading day the snapshot is from. The chart ends here.
AS_OF = date(2026, 12, 4)

# The frontend lists these tickers too (cs122/src/demo.ts); keep them in step.
COMPANIES = {
    "AAPL": {
        "name": "Apple Inc",
        "industry": "Technology",
        # Close N years before AS_OF (0 = AS_OF); the chart passes through these.
        "anchors": {6: 122.0, 5: 162.0, 4: 146.0, 3: 189.0, 2: 243.0, 1: 284.15, 0: 345.87},
        "previous_close": 346.84,
        "range_52w": (243.42, 360.83),
        "daily_volatility": 0.016,
        "metrics": {
            "peBasicExclExtraTTM": 38.52,
            "psTTM": 10.50,
            "grossMarginTTM": 48.79,
            "netProfitMarginTTM": 27.60,
            "revenueGrowthTTMYoy": 15.06,
            "beta": 1.07,
            "totalDebt/totalEquityAnnual": 0.84,
        },
    },
    "MSFT": {
        "name": "Microsoft Corp",
        "industry": "Technology",
        "anchors": {6: 214.0, 5: 323.0, 4: 245.0, 3: 369.0, 2: 437.0, 1: 477.71, 0: 450.00},
        "previous_close": 467.11,
        "range_52w": (349.2, 559.15),
        "daily_volatility": 0.015,
        "metrics": {
            "peBasicExclExtraTTM": 23.50,
            "psTTM": 9.65,
            "grossMarginTTM": 67.66,
            "netProfitMarginTTM": 41.17,
            "revenueGrowthTTMYoy": 17.91,
            "beta": 1.06,
            "totalDebt/totalEquityAnnual": 0.28,
        },
    },
    "NVDA": {
        "name": "NVIDIA Corp",
        "industry": "Semiconductors",
        "anchors": {6: 13.6, 5: 30.6, 4: 16.9, 3: 46.5, 2: 145.0, 1: 179.60, 0: 138.81},
        "previous_close": 150.57,
        "range_52w": (124.5, 243.37),
        "daily_volatility": 0.030,
        "metrics": {
            "peBasicExclExtraTTM": 14.91,
            "psTTM": 9.26,
            "grossMarginTTM": 74.92,
            "netProfitMarginTTM": 62.54,
            "revenueGrowthTTMYoy": 93.33,
            "beta": 2.32,
            "totalDebt/totalEquityAnnual": 0.14,
        },
    },
    "AMZN": {
        "name": "Amazon.com Inc",
        "industry": "Retail",
        "anchors": {6: 157.0, 5: 171.0, 4: 91.0, 3: 146.0, 2: 220.0, 1: 232.37, 0: 254.52},
        "previous_close": 258.79,
        "range_52w": (196.0, 287.2),
        "daily_volatility": 0.019,
        "metrics": {
            "peBasicExclExtraTTM": 20.57,
            "psTTM": 3.45,
            "grossMarginTTM": 51.37,
            "netProfitMarginTTM": 16.90,
            "revenueGrowthTTMYoy": 15.35,
            "beta": 1.46,
            "totalDebt/totalEquityAnnual": 0.50,
        },
    },
    "GOOGL": {
        "name": "Alphabet Inc",
        "industry": "Media",
        "anchors": {6: 91.0, 5: 143.0, 4: 100.0, 3: 131.0, 2: 174.0, 1: 319.62, 0: 285.39},
        "previous_close": 291.71,
        "range_52w": (262.73, 408.61),
        "daily_volatility": 0.018,
        "metrics": {
            "peBasicExclExtraTTM": 14.92,
            "psTTM": 7.45,
            "grossMarginTTM": 60.86,
            "netProfitMarginTTM": 50.03,
            "revenueGrowthTTMYoy": 22.21,
            "beta": 1.20,
            "totalDebt/totalEquityAnnual": 0.22,
        },
    },
    "TSLA": {
        "name": "Tesla Inc",
        "industry": "Automobiles",
        "anchors": {6: 199.0, 5: 338.0, 4: 194.0, 3: 239.0, 2: 357.0, 1: 446.75, 0: 410.65},
        "previous_close": 424.76,
        "range_52w": (297.38, 498.83),
        "daily_volatility": 0.035,
        "metrics": {
            "peBasicExclExtraTTM": 451.17,
            "psTTM": 15.67,
            "grossMarginTTM": 19.29,
            "netProfitMarginTTM": 3.11,
            "revenueGrowthTTMYoy": 8.30,
            "beta": 1.71,
            "totalDebt/totalEquityAnnual": 0.18,
        },
    },
}


# Funds with only a price history: the briefing charts SPY for the S&P 500.
# They are not companies, so they have no quote, metrics or stock page here.
FUNDS = {
    "SPY": {
        "name": "SPDR S&P 500 ETF Trust",
        # Dec 4 close and previous close, and the 52-week range: real
        # (stockanalysis.com/etf/spy/). One year ago and earlier: approximate.
        "anchors": {6: 366.0, 5: 453.0, 4: 407.0, 3: 456.0, 2: 607.0, 1: 684.4, 0: 728.08},
        "previous_close": 739.18,
        "range_52w": (629.28, 781.62),
        "daily_volatility": 0.010,
    },
}


def _article(title, description, source, url, published, entities):
    """entities: [(symbol, entity type, sentiment -1..1, match score)]."""
    return {
        "title": title,
        "description": description,
        "source": source,
        "url": url,
        "published": published,  # UTC
        "entities": entities,
    }


# The market news for the briefing, newest first.
MARKET_ARTICLES = [
    _article(
        "Nvidia Delays Its 10-Q and Says Past Internal-Control Sign-Offs "
        "“Should No Longer Be Relied Upon”",
        "Nvidia filed a late-filing notice for its fiscal third-quarter report, "
        "disclosing material weaknesses in internal controls. It says the report "
        "will come by December 9 and that past financial statements were not misstated.",
        "Yahoo Finance",
        "https://finance.yahoo.com/markets/stocks/articles/nvidia-delays-10-q-says-122219396.html",
        "2026-12-05T12:22:00Z",
        [("NVDA", "equity", -0.72, 60.0)],
    ),
    _article(
        "Tesla Stock Climbed About 23% From Nov. 20 to Dec. 3. Here's the Price "
        "at Which I Think It's a Buy.",
        "After a sharp late-November rally, Tesla gave back 3.3% on Friday to close "
        "at $410.65 as growth stocks sold off.",
        "The Motley Fool",
        "https://www.fool.com/investing/2026/12/05/tesla-stock-climbed-about-23-from-nov-20-to-dec-3-here-s-the-price-at-which-i-think-it-s-a-buy/",
        "2026-12-05T11:00:00Z",
        [("TSLA", "equity", 0.22, 55.0)],
    ),
    _article(
        "Google Stock (GOOGL) Falls 2.2% as AI Stocks Slide",
        "Alphabet closed at $285.39 on Friday as a report on OpenAI's stalled "
        "revenue hit AI-related shares across the market.",
        "Gotrade",
        "https://www.heygotrade.com/en/news/google-googl-stock-news-december-7-2026/",
        "2026-12-04T22:30:00Z",
        [("GOOGL", "equity", -0.35, 55.0)],
    ),
    _article(
        "Microsoft Stocks Fall 2.9% as OpenAI Revenue Report Clouds Its 27% Stake",
        "A Wall Street Journal report said OpenAI's annualized revenue has stalled "
        "near $50 billion since late September, short of its internal year-end "
        "target, raising questions about the value of Microsoft's stake.",
        "Yahoo Finance",
        "https://finance.yahoo.com/markets/stocks/articles/microsoft-stocks-fall-2-9-192519013.html",
        "2026-12-04T19:25:00Z",
        [("MSFT", "equity", -0.48, 58.0)],
    ),
    _article(
        "Stock Market Today, Dec. 4: Nvidia Stock Sinks 8% as SEC Filing Fears "
        "Spark a Semiconductor Sell-Off",
        "Nvidia fell 7.8% to $138.81 on a report that it would miss its quarterly "
        "filing deadline, and the PHLX Semiconductor Index dropped about 6.4%.",
        "The Motley Fool",
        "https://www.fool.com/coverage/stock-market-today/2026/12/04/stock-market-today-dec-4-nvidia-stock-sinks-8-as-sec-filing-fears-spark-a-semiconductor-sell-off/",
        "2026-12-04T21:30:00Z",
        [("NVDA", "equity", -0.66, 62.0)],
    ),
    _article(
        "Why Nvidia, Oracle, Micron, Intel, AMD, and Broadcom All Getting "
        "Clobbered Today (And What It Means for Investors)",
        "Chip stocks fell together on Friday as worries about AI spending and "
        "Nvidia's delayed filing spread across the semiconductor industry.",
        "The Motley Fool",
        "https://www.fool.com/investing/2026/12/04/why-nvidia-oracle-micron-intel-amd-and-broadcom-all-getting-clobbered-today-and-what-it-means-for-investors/",
        "2026-12-04T18:45:00Z",
        [("NVDA", "equity", -0.45, 30.0)],
    ),
    _article(
        "Amazon falls 1.65% to $254.52 on Dec 4",
        "Amazon slipped with the broader tech sell-off but held up better than "
        "chip and AI stocks; it is still up about 9.5% over the past year.",
        "MarketAlleys",
        "https://www.marketalleys.com/post/amazon-falls-1-65-to-254-52-on-dec-4-2026-12-04",
        "2026-12-04T21:15:00Z",
        [("AMZN", "equity", -0.18, 55.0)],
    ),
    _article(
        "Jobs report November 2026: Payrolls drop 6,000, unemployment 4%",
        "Payrolls unexpectedly fell in November against forecasts for a gain of "
        "about 86,000, though unemployment dipped to 4.0%. Markets still expect "
        "the Fed to raise rates on December 9.",
        "CNBC",
        "https://www.cnbc.com/2026/12/04/jobs-report-november-2026-.html",
        "2026-12-04T13:30:00Z",
        [],
    ),
    _article(
        "Apple Stocks Fall 1.43% as November App Store Growth Slows to 6%",
        "Evercore ISI data showed App Store revenue growth slowing to 6% in "
        "November from 7% in October. Apple ended the week down 3.5% at $345.87.",
        "TradingView",
        "https://www.tradingview.com/news/gurufocus:8b779611f094b:0-apple-stocks-fall-1-43-as-november-app-store-growth-slows-to-6/",
        "2026-12-03T15:00:00Z",
        [("AAPL", "equity", -0.30, 58.0)],
    ),
]

# Extra company stories, shown only on stock pages.
STOCK_ARTICLES = [
    _article(
        "MSFT Suffers Worst Week In Over 6 Years: CEO Satya Nadella Pushes For "
        "Affordable AI",
        "Microsoft closed the week at $450.00 as concerns about OpenAI's growth "
        "weighed on the stock.",
        "Stocktwits",
        "https://stocktwits.com/news-articles/markets/equity/msft-suffers-worst-week-in-over-6-years-ceo-satya-nadella-pushes-for-affordable-ai/cN5W44gR9tm",
        "2026-12-05T14:00:00Z",
        [("MSFT", "equity", -0.40, 60.0)],
    ),
    _article(
        "GOOG Stock $281.75: Waymo $140B Talks Before Fed Week",
        "Alphabet's Waymo is reportedly in talks at a $140 billion valuation, "
        "ahead of a Fed week that could move growth stocks.",
        "FinanceFeeds",
        "https://financefeeds.com/alphabet-goog-stock-281-saturday-week-ahead-waymo-140-billion-talks-bull-297-bear-272/",
        "2026-12-05T13:00:00Z",
        [("GOOGL", "equity", 0.28, 50.0)],
    ),
    _article(
        "Apple (AAPL) Stock Price Prediction: $346.90 tests support as Evercore "
        "and Bernstein hold $380 targets on Apple demand and China share gains",
        "Evercore and Bernstein kept Outperform ratings with $380 targets, citing "
        "early demand for Apple's new HomeView device and share gains in China.",
        "Blockchain.News",
        "https://blockchain.news/news/20261204-price-prediction-aapl-34690-tests-support-as-evercore-and",
        "2026-12-04T14:00:00Z",
        [("AAPL", "equity", 0.40, 55.0)],
    ),
    _article(
        "Tesla closes at $410.65 after 3.32% decline from prior close",
        "Tesla fell with other high-growth stocks on Friday after a 23% run from "
        "November 20 to December 3.",
        "MarketAlleys",
        "https://www.marketalleys.com/post/tesla-closes-at-410-65-after-3-32-decline-from-prior-close-2026-12-05",
        "2026-12-04T21:45:00Z",
        [("TSLA", "equity", -0.25, 55.0)],
    ),
]

# News about the S&P 500, for the briefing's S&P 500 section.
SP500_ARTICLES = [
    _article(
        "A higher-stakes Fed meeting, chip earnings, and more Nvidia fallout: "
        "What to watch this week",
        "The Fed decides on rates Wednesday, Broadcom and Adobe report earnings, "
        "and Nvidia's delayed quarterly filing is due by December 9.",
        "Yahoo Finance",
        "https://finance.yahoo.com/markets/article/a-higher-stakes-fed-meeting-chip-earnings-and-more-nvidia-fallout-what-to-watch-this-week-110800588.html",
        "2026-12-06T11:08:00Z",
        [("^GSPC", "index", -0.10, 30.0), ("SPY", "etf", -0.10, 25.0)],
    ),
    _article(
        "How major US stock indexes fared Friday 12/4/2026",
        "The S&P 500 fell 1.47% to 7,297.07, the Dow lost 0.77% to 50,760.79 and "
        "the Nasdaq dropped 2.37% to 24,186.78 as AI stocks slid.",
        "Yahoo Finance",
        "https://finance.yahoo.com/markets/stocks/articles/major-us-stock-indexes-fared-211829885.html",
        "2026-12-04T21:18:00Z",
        [("^GSPC", "index", -0.42, 40.0)],
    ),
    _article(
        "Stock Market Close December 4, 2026: S&P 500 7,297.07 (−1.47%)",
        "Friday's losses erased the week's gains; the S&P 500 ended the week "
        "about flat and is up roughly 6.6% for the year.",
        "Portfolio Terminal",
        "https://portfolio-terminal.com/markets/stock-market-close/december-4-2026",
        "2026-12-04T21:10:00Z",
        [("^GSPC", "index", -0.30, 35.0), ("SPY", "etf", -0.30, 25.0)],
    ),
]
