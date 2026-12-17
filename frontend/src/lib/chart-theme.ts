/**
 * Цвета Chart.js под текущую тему — в стиле shadcn charts:
 * нейтральные подписи, деликатная сетка, тултип-карточка.
 */
import { formatMoneyCompact } from '@/lib/format'

export interface ChartTheme {
  dark: boolean
  /** Подписи осей и легенды */
  tick: string
  /** Линии сетки */
  grid: string
  /** Поверхность карточки (фон тултипа, обводка активных точек) */
  surface: string
  /** Основной текст тултипа */
  tooltipText: string
  /** Рамка тултипа */
  border: string
}

export function chartTheme(): ChartTheme {
  const dark = document.documentElement.classList.contains('dark')
  return {
    dark,
    tick: dark ? '#a3a3a3' : '#737373',
    grid: dark ? 'rgba(255, 255, 255, 0.09)' : 'rgba(0, 0, 0, 0.07)',
    surface: dark ? '#262626' : '#ffffff',
    tooltipText: dark ? '#fafafa' : '#171717',
    border: dark ? 'rgba(255, 255, 255, 0.12)' : 'rgba(0, 0, 0, 0.12)',
  }
}

/**
 * Оси в стиле shadcn: без рамок, деликатная горизонтальная сетка.
 * Стакан (stacked) стартует от нуля; линейный график — автомасштаб
 * с «воздухом» (grace), чтобы динамика была видна.
 */
export function shadcnScales(
  t: ChartTheme,
  opts: { stacked?: boolean; beginAtZero?: boolean; grace?: string } = {},
) {
  const stacked = opts.stacked ?? false
  const beginAtZero = stacked || (opts.beginAtZero ?? false)
  return {
    x: {
      stacked,
      grid: { display: false },
      border: { display: false },
      ticks: { maxRotation: 0, autoSkipPadding: 16 },
    },
    y: {
      stacked,
      // Верхняя граница — динамическая: данные + запас (grace), а не «круглый» потолок
      ...(beginAtZero
        ? { beginAtZero: true, ...(opts.grace ? { grace: opts.grace } : {}) }
        : { grace: '25%' }),
      border: { display: false },
      grid: { drawTicks: false, color: t.grid },
      ticks: {
        padding: 8,
        maxTicksLimit: 6,
        callback: (v: unknown) => formatMoneyCompact(Number(v)),
      },
    },
  }
}

/** Общие стили тултипа как у shadcn: карточка со скруглением и рамкой */
export function shadcnTooltip(t: ChartTheme) {
  return {
    backgroundColor: t.surface,
    titleColor: t.tooltipText,
    bodyColor: t.tooltipText,
    borderColor: t.border,
    borderWidth: 1,
    cornerRadius: 8,
    padding: 10,
    boxPadding: 4,
    usePointStyle: true,
    titleFont: { weight: 600 as const },
  }
}

/**
 * Палитра графика под текущую тему. Значения эквивалентны CSS-переменным
 * --chart-1 / --chart-2 (oklch), но в hex — canvas и Chart.js их не понимают.
 * chart-1 — зелёный (доходы), chart-2 — красный (расходы).
 */
export function chartColors(): { income: string; expense: string } {
  const dark = document.documentElement.classList.contains('dark')
  return dark
    ? { income: '#21c188', expense: '#e23439' } // oklch(0.72 0.15 162.48) / oklch(0.6 0.21 25)
    : { income: '#00bc7d', expense: '#cc272e' } // oklch(0.696 0.17 162.48) / oklch(0.55 0.2 25)
}

/** HEX (#rrggbb) → [H, S%, L%] */
function hexToHsl(hex: string): [number, number, number] {
  const r = parseInt(hex.slice(1, 3), 16) / 255
  const g = parseInt(hex.slice(3, 5), 16) / 255
  const b = parseInt(hex.slice(5, 7), 16) / 255
  const max = Math.max(r, g, b)
  const min = Math.min(r, g, b)
  const l = (max + min) / 2
  if (max === min) return [0, 0, l * 100]
  const d = max - min
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min)
  let h: number
  if (max === r) h = (g - b) / d + (g < b ? 6 : 0)
  else if (max === g) h = (b - r) / d + 2
  else h = (r - g) / d + 4
  return [h * 60, s * 100, l * 100]
}

/** [H, S%, L%] → HEX (#rrggbb) */
function hslToHex(h: number, s: number, l: number): string {
  const sn = s / 100
  const ln = l / 100
  const k = (n: number) => (n + h / 30) % 12
  const a = sn * Math.min(ln, 1 - ln)
  const f = (n: number) => ln - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)))
  const to255 = (v: number) =>
    Math.round(v * 255)
      .toString(16)
      .padStart(2, '0')
  return `#${to255(f(0))}${to255(f(8))}${to255(f(4))}`
}

/**
 * Сдвиги оттенка относительно якорного цвета. Первый срез — всегда сам якор
 * (палитра приложения сохраняется), остальные — смежные тона в том же
 * семействе, но заметно отличающиеся по тону и светлоте.
 */
const PIE_HUE_SHIFTS = [0, 24, -24, 12, -12, 34, -34, 44, -44, 18, -18, 28]

/**
 * Палитра круговых диаграмм по категориям: акцентный цвет (зелёный для
 * доходов, красный для расходов) плюс аналоговые оттенки вокруг него —
 * один тон, но различимые срезы. Длинный список категорий зацикливается.
 */
export function categoryPieColors(kind: 'income' | 'expense'): string[] {
  const dark = document.documentElement.classList.contains('dark')
  const anchor = kind === 'income' ? chartColors().income : chartColors().expense
  const [h, s, l] = hexToHsl(anchor)
  // Границы светлоты: срезы не должны сливаться с фоном карточки
  const [lMin, lMax] = dark ? [42, 72] : [26, 60]
  return PIE_HUE_SHIFTS.map((shift, i) => {
    if (i === 0) return anchor
    const lightStep = Math.ceil(i / 2) * 5 * (i % 2 === 0 ? -1 : 1)
    const satStep = (i % 3) * 6 - 6
    return hslToHex(
      (h + shift + 360) % 360,
      Math.min(100, Math.max(35, s + satStep)),
      Math.min(lMax, Math.max(lMin, l + lightStep)),
    )
  })
}

/** Легенда в стиле shadcn: точки снизу карточки */
export function shadcnLegend(t: ChartTheme) {
  return {
    position: 'bottom' as const,
    labels: {
      usePointStyle: true,
      pointStyle: 'circle' as const,
      boxWidth: 8,
      boxHeight: 8,
      padding: 16,
      color: t.tick,
      font: { size: 12 },
    },
  }
}
