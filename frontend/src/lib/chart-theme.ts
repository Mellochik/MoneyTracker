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
  opts: { stacked?: boolean; beginAtZero?: boolean } = {},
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
      ...(beginAtZero ? { beginAtZero: true } : { grace: '25%' }),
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

/**
 * Палитра круговых диаграмм по категориям. Первый (самый крупный) срез —
 * акцентный цвет: зелёный для доходов, красный для расходов; остальные —
 * серые градации с достаточным контрастом к фону карточки в обеих темах.
 * Длинный список категорий зацикливается.
 */
export function categoryPieColors(kind: 'income' | 'expense'): string[] {
  const dark = document.documentElement.classList.contains('dark')
  const anchor = kind === 'income' ? chartColors().income : chartColors().expense
  const grays = dark
    ? ['#a3a3a3', '#5c5c5c', '#d4d4d4', '#7d7d7d', '#454545', '#b8b8b8']
    : ['#404040', '#8c8c8c', '#262626', '#6b6b6b', '#b0b0b0', '#545454']
  return [anchor, ...grays]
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
