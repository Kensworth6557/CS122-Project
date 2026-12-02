/** Shown wherever the data source has no value. */
export const NOT_AVAILABLE = 'N/A'

export function normalizeTicker(input: string): string {
  return input.trim().toUpperCase()
}

export function formatPrice(value: number | null): string {
  if (value === null) return NOT_AVAILABLE
  return value.toLocaleString('en-US', { style: 'currency', currency: 'USD' })
}

export function formatChange(percent: number | null): string {
  if (percent === null) return NOT_AVAILABLE
  return `${percent > 0 ? '+' : ''}${percent.toFixed(2)}%`
}

export function changeClass(percent: number | null): string {
  if (percent === null) return ''
  if (percent > 0) return 'positive'
  if (percent < 0) return 'negative'
  return ''
}
