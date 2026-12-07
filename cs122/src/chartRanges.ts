import type { PricePoint } from './types'

export const RANGES = ['1M', '6M', 'YTD', '1Y', '5Y'] as const
export type Range = (typeof RANGES)[number]

export const RANGE_LABELS: Record<Range, string> = {
  '1M': 'past month',
  '6M': 'past 6 months',
  YTD: 'year to date',
  '1Y': 'past year',
  '5Y': 'past 5 years',
}

/** Parses YYYY-MM-DD as a UTC date, so time zones never shift the day. */
export function parseDay(day: string): Date {
  return new Date(`${day}T00:00:00Z`)
}

function isoDay(date: Date): string {
  return date.toISOString().slice(0, 10)
}

/** The date a range measures from, relative to the latest data point. */
export function rangeStart(range: Range, latest: string): string {
  const date = parseDay(latest)
  switch (range) {
    case '1M':
      date.setUTCMonth(date.getUTCMonth() - 1)
      break
    case '6M':
      date.setUTCMonth(date.getUTCMonth() - 6)
      break
    case 'YTD':
      // Measured from the last close of the previous year.
      return `${date.getUTCFullYear() - 1}-12-31`
    case '1Y':
      date.setUTCFullYear(date.getUTCFullYear() - 1)
      break
    case '5Y':
      date.setUTCFullYear(date.getUTCFullYear() - 5)
      break
  }
  return isoDay(date)
}

/**
 * The points for a range, starting from the last close on or before the
 * range start, so the change is measured from a real starting price.
 * points must be oldest first.
 */
export function sliceRange(points: PricePoint[], range: Range): PricePoint[] {
  if (points.length === 0) return []
  const start = rangeStart(range, points[points.length - 1].date)
  let first = 0
  for (let i = 0; i < points.length; i++) {
    if (points[i].date <= start) first = i
    else break
  }
  return points.slice(first)
}

/** Rounded axis ticks covering min..max, about `count` of them. */
export function niceTicks(min: number, max: number, count = 4): number[] {
  if (min === max) {
    const pad = Math.abs(min) * 0.05 || 1
    return niceTicks(min - pad, max + pad, count)
  }
  const raw = (max - min) / count
  const magnitude = 10 ** Math.floor(Math.log10(raw))
  const step =
    [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= raw) ??
    10 * magnitude
  // From the last tick at or below min to the first tick at or above max, so
  // the line always stays inside the axis.
  const first = Math.floor(min / step)
  const last = Math.ceil(max / step)
  const ticks: number[] = []
  for (let i = first; i <= last; i++) {
    ticks.push(Number((i * step).toFixed(10)))
  }
  return ticks
}
