**Wallstreet Brief**

Authors: Kenny, Jason Y.

Description: Our project grabs all the news in the financial world and concises it into a 5-10 brief read to give the user useful information when deciding what stocks to buy. It will utilize free APIs to retrieve articles, stock prices, company information, etc. It will serve the user data through our React UI that's connected to our FastAPI backend that will facilitate our API calls and serve data to the UI for our users to see. Each briefing explains the biggest takeaways in the financial world for a current day, why it matters, and whether information thats being gathered could indicate a share being 'bullish', 'bearish', or neutral. Users would also be able to create watchlists for certain stocks, track market sentiment, and view personalized updates through an interactive dashboard.


**Project Outline:**
- Interface plan: Our project will be a web application utilizing React for UI and FastAPI to serve data to the UI. 
- Data Collection and Storage Plan: In order to gather financial data/news for the current day, we're going to use a mixture of web scraping and financial/stock related APIs for our FastAPI backend to use and serve data with.
- Data Analysis and Visualization Plan: Given the data retrieved from the APIs, we will collect the most recent news for the day and give a summary of the biggest takeaways in the financial world in a paragraph. In addition the summary, we will also provide an individual ticker rating based on the fundamental metrics such as Valuation Ratios, Profitability Margins, Revenue Growth, and Risk. After a query for a stock, we will display the current price and metrics, our own score recommending to buy, sell, or hold, and related news to the stock.


# How Python is used

Python is the engine of the project. The React app only displays things; everything that fetches, cleans, calculates or decides runs in the Python backend (`backend/`, about 2,500 lines including tests).

| Job | What Python does | Where |
|---|---|---|
| **Serving the app** | A FastAPI web server with `async` routes. It validates tickers, turns upstream failures into clean HTTP errors, and picks live or demo data per request. | `main.py` |
| **Calling the APIs** | One small client per service (Finnhub for prices and company data, Marketaux for news, Twelve Data for price history), all built on `httpx` async requests. A shared helper sets timeouts, detects rate limits, keeps API keys out of error messages, and follows redirects only to approved hosts. | `clients/` |
| **Fetching in parallel** | `asyncio.gather` makes independent calls at the same time, for example a stock's quote, profile and metrics, so a stock page loads in the time of the slowest call, not the sum of all three. | `main.py` |
| **Staying inside free limits** | An in-memory cache with expiry times (a minute for quotes, a day for company metrics, three hours for market news). Simultaneous requests for the same data share one upstream call. By design the news APIs use at most 36 of Marketaux's 100 daily requests. | `cache.py` |
| **Data analysis** | Plain Python functions turn raw API responses into what the UI shows (see below). | `data_analysis/financial_metrics.py` |
| **Keys and configuration** | `python-dotenv` loads API keys from `backend/.env`, with a clear error if one is missing. | `config.py` |
| **Demo data** | Python stand-ins for the three API clients return a saved market snapshot in the real APIs' formats, and generate repeatable simulated daily prices with a seeded random generator and `math`. The rest of the backend can't tell the difference. | `demo/` |
| **Testing** | 51 `unittest` tests run against fake API responses, so they never touch a real API or use quota. | `tests/` |

**Data analysis calculations.** All of this is in `data_analysis/financial_metrics.py`:

- **Cleaning and normalizing:** reads Finnhub's differently named metrics, converts percentages (such as 27.6) to fractions (0.276), and treats missing or invalid values as "not available" instead of guessing.
- **Metric groups:** valuation (P/E, price-to-sales), profitability (gross and net margin), growth (revenue growth) and risk (beta, debt-to-equity).
- **Our 0 to 100 score:** starts at 50 and adds or subtracts points for each metric, for example +10 for a P/E of 20 or below and -10 for a P/E above 60. A score of 70 or more is a **buy**, 40 or less is a **sell**, and anything between is a **hold**. If fewer than three metrics are available there is no score. It is a simple educational model, not investment advice.
- **News sentiment:** averages each article's company sentiment scores, then labels it **bullish** (at least +0.15), **bearish** (at most -0.15) or **neutral**. Counting the labels across the day's stories gives the overall market sentiment.
- **Daily briefing:** merges several pages of news, drops duplicates, keeps the top stories, links each story's tickers (only symbols Finnhub supports), writes a summary line from the sentiment counts, and builds the S&P 500 section.
- **Price history:** validates Twelve Data's daily bars and returns clean, date-sorted closing prices. The frontend cuts them into the 1M, 6M, YTD, 1Y and 5Y chart ranges.

**Python libraries:** FastAPI and uvicorn (web server), httpx (API calls), python-dotenv (keys), and from the standard library `asyncio`, `dataclasses`, `re`, `math`, `random`, `datetime`, `logging` and `unittest`.

**Web scraping.** The code does not scrape web pages. All the data comes from the three APIs above, which return structured JSON, so scraping hasn't been needed. The project outline mentions scraping as a possible extra source; if we add it, it would go in `backend/clients/` as another small module (for example with `httpx` and a parser such as BeautifulSoup) and feed the same analysis code.


# Setup

The app has two parts that run side by side: a Python backend (`backend/`) and a React frontend (`cs122/`). **You don't need any API keys to try it.** The app starts in demo mode, which uses a saved snapshot of market data and makes no API calls. Keys are only needed for live data (see [Live data](#live-data-api-keys)).

## What you need

| Tool | Version | Check with |
|---|---|---|
| Python | 3.10 or newer (developed on 3.12) | `python --version` |
| Node.js (includes npm) | 20.19+ or 22.12+ (developed on 24) | `node --version` |
| Git | any recent version | `git --version` |

## 1. Get the code

```
git clone https://github.com/Kensworth6557/CS122-Project.git
cd CS122-Project
```

## 2. Start the backend

Run these from the `backend/` folder. The first four lines are a one-time setup.

**Windows (PowerShell)**

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --port 8000
```

**macOS / Linux**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --port 8000
```

The backend is ready when it prints `Uvicorn running on http://127.0.0.1:8000`. Leave it running.

- Next time, activate the virtual environment again (the `Activate` line) and run only the `uvicorn` line.
- If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope Process Bypass` first, or skip activating and use `.venv\Scripts\python -m uvicorn main:app --port 8000`.
- Add `--reload` to restart on code changes while developing. Don't use it with live API keys: each restart clears the cache and spends API quota again.

## 3. Start the frontend

In a second terminal:

```
cd cs122
npm install
npm run dev
```

Open the address it prints, normally **http://localhost:5173**. The dev server forwards `/api` requests to the backend on port 8000, so the backend must be running.

## 4. Check that it works

You should see the dashboard with a yellow "Demo mode" banner and a **Demo data** switch in the top right. Try:

- **Dashboard:** today's brief, market sentiment and a starter watchlist (AAPL, NVDA, TSLA).
- **Briefing:** the S&P 500 chart and news, then the day's takeaways with links to the articles.
- **Search a ticker** (top bar), such as `AAPL`: price chart, our score, metrics and related news.

# Demo mode and live mode

Demo mode is **on by default**. The **Demo data** switch in the header turns it off, and the browser remembers the choice.

| | Demo mode (default) | Live mode |
|---|---|---|
| Data | Saved snapshot of the close on Friday, Dec 4, 2026 | Real APIs, called as you use the app |
| Needs keys | No | Yes |
| Tickers | AAPL, MSFT, NVDA, AMZN, GOOGL, TSLA (and SPY for the S&P 500 chart) | Any US-listed ticker |
| Watchlist | Its own list, starting with AAPL, NVDA, TSLA | Its own list |

In demo mode the prices, metrics, headlines and links are real, copied from public pages. The daily prices between a few real reference prices are simulated, and news sentiment is estimated. The backend still runs its normal analysis on this data (scores, sentiment, briefing). Searching for other tickers is unavailable because it needs live API calls. The data is in `backend/demo/`.

## Live data (API keys)

1. Sign up for a free key at each service:
   - **Finnhub**, https://finnhub.io: prices, company info and metrics. About 60 requests a minute. Personal use only.
   - **Marketaux**, https://www.marketaux.com: news with sentiment. **100 requests a day**, 3 articles each.
   - **Twelve Data**, https://twelvedata.com: price history for the charts. 800 requests a day, 8 a minute. Personal use only.
2. In `backend/`, copy `.env.example` to `.env` and fill in your keys:

   ```
   FINNHUB_API_KEY=your-key
   MARKETAUX_API_KEY=your-key
   TWELVEDATA_API_KEY=your-key
   ```

   The names must match exactly (note `TWELVEDATA`, with no underscore between TWELVE and DATA).
3. Restart the backend, then switch **Demo data** off in the app.

Rules for keys:
- `.env` is ignored by git. **Never commit it or paste keys into chat, issues or screenshots.**
- The free plans limit personal use, so each teammate should use their own keys.
- The backend caches responses in memory to save quota, but the Marketaux daily limit is small. If the news stops loading with a 502 or 503 error, you have likely used up the day's requests (Marketaux answers with a 402 when the quota is gone). Switch back to demo mode.

# Tests and checks

Run these from the folder shown. None of them calls a real API.

```
cd backend
python -m unittest discover tests    # backend tests, with fake API responses

cd cs122
npm run lint                         # style and bug checks
npm run build                        # type-checks, then builds into cs122/dist
```

`backend/check_apis.py` calls each real API once for one ticker (`python check_apis.py AAPL`) to confirm your keys work. It **uses live quota**, so run it only when you need to.

# How it fits together

```
React app (cs122/)  -->  /api/...  -->  FastAPI backend (backend/main.py)
                                          |-- clients/         Finnhub, Marketaux, Twelve Data
                                          |-- demo/            saved snapshot used in demo mode
                                          |-- data_analysis/   scores, sentiment, briefing
                                          `-- cache.py         in-memory cache to save quota
```

| Folder or file | What it does |
|---|---|
| `cs122/src/pages/` | Dashboard, Briefing, Stock and Watchlist pages |
| `cs122/src/components/` | Price chart, metrics, news list, layout and shared pieces |
| `cs122/src/api/client.ts` | All calls to the backend |
| `cs122/src/demo.ts` | Demo mode switch and the list of demo tickers |
| `backend/main.py` | The API routes |
| `backend/data_analysis/financial_metrics.py` | Turns API data into scores, sentiment and the briefing |
| `backend/clients/` | One small client per external API |
| `backend/demo/` | Demo data and stand-ins for the three API clients |
| `backend/tests/` | Backend tests |

The backend routes:

| Route | Returns |
|---|---|
| `GET /api/briefing` | The day's takeaways, summary and S&P 500 section |
| `GET /api/market-sentiment` | Counts of bullish, bearish and neutral stories |
| `GET /api/stocks/{ticker}` | Price, metrics, our score and recommendation, related news (add `?news=false` to skip the news) |
| `GET /api/stocks/{ticker}/history` | Daily closing prices for the chart |

The app sends the header `X-Demo-Mode: 1` in demo mode. Requests without it use the real APIs.

# Troubleshooting

| Problem | Fix |
|---|---|
| The page loads but shows "Could not load" errors | The backend isn't running. Start it (step 2) and reload. |
| `Address already in use` on port 8000 | An old backend is still running. Stop it, or use another port and change the proxy target in `cs122/vite.config.ts`. |
| `ModuleNotFoundError` when starting the backend | The virtual environment isn't active, or you skipped `pip install -r requirements.txt`. Also run `uvicorn` from inside `backend/`. |
| Changes to the frontend don't show up | Restart `npm run dev` and hard-refresh the browser. |
| Live mode: 500 error mentioning a missing key | A name in `backend/.env` is wrong or empty. Compare it with `.env.example`, then restart the backend. |
| Live mode: 502 or 503 error | An API is down, or its rate limit or daily quota is used up (503 means a rate limit). Wait, or use demo mode. |
| Live mode: a ticker is "not found" | Only US-listed tickers that Finnhub covers are supported. |
