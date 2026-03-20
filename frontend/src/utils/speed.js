/**
 * utils/speed.js — Speed display utilities and colour palette.
 */

export const SPEED_COLORS = {
  100:  { bg: 'bg-emerald-900/50', border: 'border-emerald-600/60', text: 'text-emerald-400', bar: '#22c55e' },
  200:  { bg: 'bg-blue-900/50',    border: 'border-blue-600/60',    text: 'text-blue-400',    bar: '#3b82f6' },
  400:  { bg: 'bg-orange-900/50',  border: 'border-orange-600/60',  text: 'text-orange-400',  bar: '#f97316' },
  800:  { bg: 'bg-purple-900/50',  border: 'border-purple-600/60',  text: 'text-purple-400',  bar: '#a855f7' },
  1600: { bg: 'bg-red-900/50',     border: 'border-red-600/60',     text: 'text-red-400',     bar: '#ef4444' },
}

export const SPEED_OPTIONS = [100, 200, 400, 800, 1600]

/** Return human-readable label for a speed value. */
export function speedLabel(speed) {
  if (!speed) return '—'
  return speed >= 1000 ? `${speed / 1000}T` : `${speed}G`
}

/** Return Tailwind colour classes for a given speed. */
export function speedColor(speed) {
  return SPEED_COLORS[speed] ?? { bg: 'bg-slate-800', border: 'border-slate-600', text: 'text-slate-400', bar: '#64748b' }
}

/** Compute fill percentage for a load bar, capped at 100%. */
export function loadPercent(load, maxLoad = 3200) {
  return Math.min((load / maxLoad) * 100, 100)
}

/** Return a colour for a load bar based on utilisation. */
export function loadBarColor(pct) {
  if (pct >= 90) return '#ef4444'
  if (pct >= 70) return '#f97316'
  if (pct >= 40) return '#22d3ee'
  return '#22c55e'
}
