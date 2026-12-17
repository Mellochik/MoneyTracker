/** Русские подписи для перечислений и классы сумм. */

import type { AccountType, Frequency, TransactionType } from './api'

export const TYPE_LABELS: Record<TransactionType, string> = {
  income: 'Доход',
  expense: 'Расход',
}

export const ACCOUNT_TYPE_LABELS: Record<AccountType, string> = {
  cash: 'Наличные',
  card: 'Карта',
  bank: 'Банковский счёт',
}

export const FREQUENCY_LABELS: Record<Frequency, string> = {
  weekly: 'Еженедельно',
  monthly: 'Ежемесячно',
  yearly: 'Ежегодно',
}

/** Цвет суммы: доход — зелёный (chart-1), расход — красный (destructive). */
export function amountClass(type: TransactionType): string {
  return type === 'income' ? 'text-chart-1' : 'text-destructive'
}
