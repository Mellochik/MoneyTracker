/** Форматирование дат, месяцев и сумм для русской локали. */

const MONTHS_FULL = [
  'Январь',
  'Февраль',
  'Март',
  'Апрель',
  'Май',
  'Июнь',
  'Июль',
  'Август',
  'Сентябрь',
  'Октябрь',
  'Ноябрь',
  'Декабрь',
]

const MONTHS_SHORT = [
  'Янв',
  'Фев',
  'Мар',
  'Апр',
  'Май',
  'Июн',
  'Июл',
  'Авг',
  'Сен',
  'Окт',
  'Ноя',
  'Дек',
]

const money = new Intl.NumberFormat('ru-RU', {
  style: 'currency',
  currency: 'RUB',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

/** 80000 → «80 000,00 ₽». */
export function formatMoney(value: number): string {
  return money.format(value)
}

const moneyCompact = new Intl.NumberFormat('ru-RU', {
  notation: 'compact',
  maximumFractionDigits: 1,
})

/** Компактная сумма для подписей осей: 80000 → «80 тыс». */
export function formatMoneyCompact(value: number): string {
  return moneyCompact.format(value)
}

/** 'YYYY-MM-DD' → 'ДД.ММ.ГГГГ' (без сдвига таймзоны). */
export function formatDate(isoDate: string): string {
  const [year, month, day] = isoDate.split('-')
  return `${day}.${month}.${year}`
}

/** 'YYYY-MM' → 'Декабрь 2026' либо 'Дек 26'. */
export function formatMonth(month: string, style: 'full' | 'short' = 'full'): string {
  const [year, number] = month.split('-')
  const index = Number(number) - 1
  if (style === 'short') {
    return `${MONTHS_SHORT[index]} ${year.slice(2)}`
  }
  return `${MONTHS_FULL[index]} ${year}`
}

/** Локальная дата сегодня в формате 'YYYY-MM-DD'. */
export function todayIso(): string {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

/** Текущий месяц в формате 'YYYY-MM'. */
export function currentMonth(): string {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
}

/** Последние `count` месяцев (включая текущий), от новых к старым. */
export function recentMonths(count: number): string[] {
  const result: string[] = []
  const now = new Date()
  let year = now.getFullYear()
  let month = now.getMonth() + 1
  for (let i = 0; i < count; i++) {
    result.push(`${year}-${String(month).padStart(2, '0')}`)
    month -= 1
    if (month === 0) {
      month = 12
      year -= 1
    }
  }
  return result
}