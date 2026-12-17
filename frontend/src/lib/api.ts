/** Typed-клиент API MoneyTracker. */

export type TransactionType = 'income' | 'expense'
export type AccountType = 'cash' | 'card' | 'bank'
export type Frequency = 'weekly' | 'monthly' | 'yearly'

export interface Account {
  id: number
  name: string
  type: AccountType
  created_at: string
}

export interface AccountInput {
  name: string
  type: AccountType
}

export interface Category {
  id: number
  name: string
  type: TransactionType
  created_at: string
}

export interface CategoryInput {
  name: string
  type: TransactionType
}

/** Фото, прикреплённое к операции. */
export interface Attachment {
  id: number
  transaction_id: number
  filename: string
  content_type: string
  size: number
}

export interface Transaction {
  id: number
  type: TransactionType
  amount: number
  date: string
  description: string | null
  category_id: number
  account_id: number
  recurring_rule_id: number | null
  attachments: Attachment[]
}

export interface TransactionInput {
  type: TransactionType
  amount: number
  date: string
  description: string | null
  category_id: number
  account_id: number
}

export interface TransactionsPage {
  items: Transaction[]
  total: number
  page: number
  page_size: number
}

export interface TransactionFilters {
  type?: TransactionType
  category_id?: number
  account_id?: number
  date_from?: string
  date_to?: string
}

export interface RecurringRule {
  id: number
  type: TransactionType
  amount: number
  frequency: Frequency
  start_date: string
  end_date: string | null
  category_id: number
  account_id: number
  last_generated: string | null
  created_at: string
}

export interface RecurringRuleInput {
  type: TransactionType
  amount: number
  frequency: Frequency
  start_date: string
  end_date: string | null
  category_id: number
  account_id: number
}

export interface CategorySum {
  category_id: number
  name: string
  type: TransactionType
  total: number
}

export interface MonthPoint {
  month: string
  income: number
  expense: number
}

export interface Summary {
  month: string
  month_income: number
  month_expense: number
  month_balance: number
  prev_income: number
  prev_expense: number
  prev_balance: number
  by_category: CategorySum[]
  monthly: MonthPoint[]
}

export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message)
    this.name = 'ApiError'
  }
}

/** Человекочитаемое сообщение об ошибке для toast. */
export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Неизвестная ошибка'
}

/** Скачать файл по URL под указанным именем (через Blob + временную ссылку). */
async function downloadFile(url: string, filename: string): Promise<void> {
  const res = await fetch(url)
  if (!res.ok) throw new ApiError('Не удалось скачать файл', res.status)
  const blob = await res.blob()
  const objectUrl = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = objectUrl
  link.download = filename
  link.click()
  URL.revokeObjectURL(objectUrl)
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`
    try {
      const body = (await res.json()) as { detail?: unknown }
      if (typeof body.detail === 'string') {
        detail = body.detail
      } else if (Array.isArray(body.detail)) {
        detail = body.detail.map((item) => String(item.msg)).join('; ')
      }
    } catch {
      // тело не JSON — оставляем statusText
    }
    throw new ApiError(detail, res.status)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

function buildQuery(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') {
      search.set(key, String(value))
    }
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

export const accountsApi = {
  list(): Promise<Account[]> {
    return request('/api/accounts')
  },
  create(input: AccountInput): Promise<Account> {
    return request('/api/accounts', { method: 'POST', body: JSON.stringify(input) })
  },
  update(id: number, input: AccountInput): Promise<Account> {
    return request(`/api/accounts/${id}`, { method: 'PATCH', body: JSON.stringify(input) })
  },
  remove(id: number): Promise<void> {
    return request(`/api/accounts/${id}`, { method: 'DELETE' })
  },
}

export const categoriesApi = {
  list(): Promise<Category[]> {
    return request('/api/categories')
  },
  create(input: CategoryInput): Promise<Category> {
    return request('/api/categories', { method: 'POST', body: JSON.stringify(input) })
  },
  update(id: number, input: CategoryInput): Promise<Category> {
    return request(`/api/categories/${id}`, { method: 'PATCH', body: JSON.stringify(input) })
  },
  remove(id: number): Promise<void> {
    return request(`/api/categories/${id}`, { method: 'DELETE' })
  },
}

export const transactionsApi = {
  list(
    filters: TransactionFilters = {},
    page = 1,
    pageSize = 20,
  ): Promise<TransactionsPage> {
    const query = buildQuery({
      type: filters.type,
      category_id: filters.category_id,
      account_id: filters.account_id,
      date_from: filters.date_from,
      date_to: filters.date_to,
      page,
      page_size: pageSize,
    })
    return request(`/api/transactions${query}`)
  },
  /** Экспорт отфильтрованных транзакций: csv или xlsx. */
  exportData(filters: TransactionFilters = {}, format: 'csv' | 'xlsx' = 'csv'): Promise<Blob> {
    const query = buildQuery({
      type: filters.type,
      category_id: filters.category_id,
      account_id: filters.account_id,
      date_from: filters.date_from,
      date_to: filters.date_to,
      format,
    })
    return fetch(`/api/transactions/export${query}`).then((res) => {
      if (!res.ok) throw new ApiError(`Ошибка экспорта: ${res.status}`, res.status)
      return res.blob()
    })
  },
  create(input: TransactionInput): Promise<Transaction> {
    return request('/api/transactions', { method: 'POST', body: JSON.stringify(input) })
  },
  update(id: number, input: TransactionInput): Promise<Transaction> {
    return request(`/api/transactions/${id}`, { method: 'PATCH', body: JSON.stringify(input) })
  },
  remove(id: number): Promise<void> {
    return request(`/api/transactions/${id}`, { method: 'DELETE' })
  },
  /** Загрузить фото к операции (JPEG/PNG/WebP, до 10 МБ). */
  uploadAttachment(transactionId: number, file: File): Promise<Attachment> {
    const fd = new FormData()
    fd.append('file', file)
    // headers: {} сбрасывает JSON-заголовок из request(), чтобы браузер сам
    // поставил multipart boundary
    return request(`/api/transactions/${transactionId}/attachments`, {
      method: 'POST',
      body: fd,
      headers: {},
    })
  },
  deleteAttachment(id: number): Promise<void> {
    return request(`/api/attachments/${id}`, { method: 'DELETE' })
  },
  /** URL файла для <img src> — отдаётся бэкендом как есть. */
  attachmentUrl(id: number): string {
    return `/api/attachments/${id}`
  },
  /** Скачать фото под исходным именем файла. */
  downloadAttachment(id: number, filename: string): Promise<void> {
    return downloadFile(`/api/attachments/${id}`, filename)
  },
}

export const recurringApi = {
  list(): Promise<RecurringRule[]> {
    return request('/api/recurring')
  },
  create(input: RecurringRuleInput): Promise<RecurringRule> {
    return request('/api/recurring', { method: 'POST', body: JSON.stringify(input) })
  },
  update(id: number, input: RecurringRuleInput): Promise<RecurringRule> {
    return request(`/api/recurring/${id}`, { method: 'PATCH', body: JSON.stringify(input) })
  },
  remove(id: number): Promise<void> {
    return request(`/api/recurring/${id}`, { method: 'DELETE' })
  },
}

export const summaryApi = {
  get(month?: string): Promise<Summary> {
    const query = buildQuery({ month })
    return request(`/api/summary${query}`)
  },
}
