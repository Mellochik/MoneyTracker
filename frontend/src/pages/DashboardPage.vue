<script setup lang="ts">
import { ArrowDownRightIcon, ArrowUpRightIcon, InboxIcon } from '@lucide/vue'
import type { ChartConfiguration, TooltipItem } from 'chart.js'
import { computed, onMounted, ref, watch } from 'vue'

import ChartCanvas from '@/components/chart-canvas.vue'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Table, TableBody, TableCell, TableEmpty, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

import {
  accountsApi,
  categoriesApi,
  errorMessage,
  summaryApi,
  transactionsApi,
} from '@/lib/api'
import type { Account, Category, Summary, Transaction } from '@/lib/api'
import { categoryPieColors, chartColors, chartTheme, shadcnLegend, shadcnScales, shadcnTooltip } from '@/lib/chart-theme'
import { currentMonth, formatDate, formatMoney, formatMonth, recentMonths } from '@/lib/format'
import { amountClass } from '@/lib/labels'
import { themeVersion } from '@/theme'

const monthOptions = recentMonths(12)

const month = ref(currentMonth())
const summary = ref<Summary | null>(null)
const categories = ref<Category[]>([])
const accounts = ref<Account[]>([])
const recent = ref<Transaction[]>([])
const loading = ref(true)

const pct = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 1 })

/**
 * Динамика доходов и расходов по месяцам: две наложенные линии
 * с полупрозрачной областью под ними (стиль shadcn charts, как в HomeTracker).
 */
const chartConfig = computed<ChartConfiguration>(() => {
  void themeVersion.value // перерисовка при смене темы
  const t = chartTheme()
  const c = chartColors()
  const points = summary.value?.monthly ?? []
  /** Цвет линии + полупрозрачная заливка под ней */
  const area = (color: string) => ({ line: color, fill: `${color}26` }) // ~15% альфа
  const income = area(c.income)
  const expense = area(c.expense)
  return {
    type: 'line',
    data: {
      labels: points.map(p => formatMonth(p.month, 'short')),
      datasets: [
        {
          label: 'Доходы',
          data: points.map(p => p.income),
          borderColor: income.line,
          backgroundColor: income.fill,
          fill: true,
          tension: 0.35,
          borderWidth: 2,
          // Точки не рисуются — появляются только под курсором
          pointRadius: 0,
          pointHoverRadius: 5,
          pointHitRadius: 12,
          pointBackgroundColor: income.line,
          pointBorderColor: t.surface,
          pointBorderWidth: 1.5,
        },
        {
          label: 'Расходы',
          data: points.map(p => p.expense),
          borderColor: expense.line,
          backgroundColor: expense.fill,
          fill: true,
          tension: 0.35,
          borderWidth: 2,
          // Точки не рисуются — появляются только под курсором
          pointRadius: 0,
          pointHoverRadius: 5,
          pointHitRadius: 12,
          pointBackgroundColor: expense.line,
          pointBorderColor: t.surface,
          pointBorderWidth: 1.5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: shadcnLegend(t),
        tooltip: {
          ...shadcnTooltip(t),
          callbacks: {
            label: (ctx: TooltipItem<'line'>) =>
              ` ${ctx.dataset.label}: ${formatMoney(Number(ctx.parsed.y))}`,
          },
        },
      },
      // Область под линиями опирается на ноль; верх — динамически
      // по данным с запасом 10%, чтобы пики не упирались в потолок
      scales: shadcnScales(t, { beginAtZero: true, grace: '10%' }),
    },
  }
})

/** '2026-12' → '2026-11' (без сдвига таймзоны) */
function prevMonthKey(monthKey: string): string {
  const [y, m] = monthKey.split('-').map(Number)
  const d = new Date(y, m - 2, 1)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

const prevMonthName = computed(() => {
  const s = summary.value
  return s ? formatMonth(prevMonthKey(s.month)) : ''
})

type DeltaDir = 'up' | 'down' | 'flat'

interface Delta {
  text: string
  dir: DeltaDir
}

/** Изменение в процентах; если базовый месяц был нулевым — сравнивать не с чем */
function pctDelta(current: number, prev: number): Delta | null {
  if (prev === 0) return null
  const d = Math.round(((current - prev) / Math.abs(prev)) * 100 * 10) / 10
  if (d === 0) return { text: 'Без изменений', dir: 'flat' }
  return { text: `${d > 0 ? '+' : '−'}${pct.format(Math.abs(d))}%`, dir: d > 0 ? 'up' : 'down' }
}

/** Изменение на абсолютную сумму — для баланса (проценты от знака бессмысленны) */
function moneyDelta(current: number, prev: number): Delta | null {
  if (prev === 0 && current === 0) return null
  const d = current - prev
  if (Math.abs(d) < 0.005) return { text: 'Без изменений', dir: 'flat' }
  return { text: `${d > 0 ? '+' : '−'}${formatMoney(Math.abs(d))}`, dir: d > 0 ? 'up' : 'down' }
}

const incomeDelta = computed(() => {
  const s = summary.value
  return s ? pctDelta(s.month_income, s.prev_income) : null
})

const expenseDelta = computed(() => {
  const s = summary.value
  return s ? pctDelta(s.month_expense, s.prev_expense) : null
})

const balanceDelta = computed(() => {
  const s = summary.value
  return s ? moneyDelta(s.month_balance, s.prev_balance) : null
})

/** Зелёный — «хорошо»: для доходов/баланса рост, для расходов — снижение */
function toneClass(increaseIsGood: boolean, dir: DeltaDir): string {
  if (dir === 'flat') return 'text-muted-foreground'
  const good = dir === 'up' ? increaseIsGood : !increaseIsGood
  return good ? 'text-chart-1' : 'text-destructive'
}

const categoryName = computed(() => new Map(categories.value.map(c => [c.id, c.name])))
const accountName = computed(() => new Map(accounts.value.map(a => [a.id, a.name])))

const expenseByCategory = computed(() =>
  (summary.value?.by_category ?? []).filter(c => c.type === 'expense'),
)
const incomeByCategory = computed(() =>
  (summary.value?.by_category ?? []).filter(c => c.type === 'income'),
)

/** Круговая диаграмма по категориям: сумма + доля в процентах в тултипе */
function pieConfig(
  items: { name: string; total: number }[],
  kind: 'income' | 'expense',
): ChartConfiguration {
  void themeVersion.value // перерисовка при смене темы
  const t = chartTheme()
  const colors = categoryPieColors(kind)
  const total = items.reduce((s, c) => s + c.total, 0) || 1
  return {
    type: 'pie',
    data: {
      labels: items.map(c => c.name),
      datasets: [
        {
          data: items.map(c => c.total),
          backgroundColor: items.map((_, i) => colors[i % colors.length]),
          borderColor: t.surface,
          // У одиночного среза рамка даёт видимый шов — рисуем без неё
          borderWidth: items.length > 1 ? 2 : 0,
          hoverOffset: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: shadcnLegend(t),
        tooltip: {
          ...shadcnTooltip(t),
          callbacks: {
            label: (ctx: TooltipItem<'pie'>) => {
              const value = Number(ctx.parsed)
              const share = Math.round((value / total) * 1000) / 10
              return ` ${ctx.label}: ${formatMoney(value)} (${pct.format(share)}%)`
            },
          },
        },
      },
    },
  }
}

const expensePieConfig = computed(() => pieConfig(expenseByCategory.value, 'expense'))
const incomePieConfig = computed(() => pieConfig(incomeByCategory.value, 'income'))

async function loadSummary(): Promise<void> {
  const data = await summaryApi.get(month.value)
  summary.value = data
}

onMounted(async () => {
  try {
    const [summaryData, categoryList, accountList, page] = await Promise.all([
      summaryApi.get(month.value),
      categoriesApi.list(),
      accountsApi.list(),
      transactionsApi.list({}, 1, 8),
    ])
    summary.value = summaryData
    categories.value = categoryList
    accounts.value = accountList
    recent.value = page.items
  }
  catch (error) {
    summary.value = null
    console.error(errorMessage(error))
  }
  finally {
    loading.value = false
  }
})

watch(month, async () => {
  loading.value = true
  try {
    await loadSummary()
  }
  catch (error) {
    console.error(errorMessage(error))
  }
  finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="grid gap-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-semibold tracking-tight">
          Обзор
        </h1>
        <p class="text-muted-foreground text-sm">
          Статистика доходов и расходов
        </p>
      </div>
      <Select v-model="month">
        <SelectTrigger class="w-44">
          <SelectValue placeholder="Выберите месяц" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem v-for="option in monthOptions" :key="option" :value="option">
            {{ formatMonth(option) }}
          </SelectItem>
        </SelectContent>
      </Select>
    </div>

    <template v-if="loading">
      <div class="grid gap-4 sm:grid-cols-3">
        <Skeleton v-for="i in 3" :key="i" class="h-32 rounded-xl" />
      </div>
      <Skeleton class="h-95 rounded-xl" />
    </template>

    <template v-else-if="summary">
      <div class="grid gap-4 sm:grid-cols-3">
        <Card size="sm">
          <CardHeader>
            <CardTitle class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <span class="inline-block size-2.5 rounded-full bg-chart-1" />
              Доходы за месяц
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p class="text-2xl font-semibold tabular-nums">
              {{ formatMoney(summary.month_income) }}
            </p>
            <p class="mt-1 flex items-center gap-1 text-xs">
              <template v-if="incomeDelta">
                <ArrowUpRightIcon
                  v-if="incomeDelta.dir === 'up'"
                  class="size-3.5 shrink-0"
                  :class="toneClass(true, incomeDelta.dir)"
                  data-icon
                />
                <ArrowDownRightIcon
                  v-else-if="incomeDelta.dir === 'down'"
                  class="size-3.5 shrink-0"
                  :class="toneClass(true, incomeDelta.dir)"
                  data-icon
                />
                <span class="font-medium" :class="toneClass(true, incomeDelta.dir)">
                  {{ incomeDelta.text }}
                </span>
                <span class="text-muted-foreground">к {{ prevMonthName }}</span>
              </template>
              <span v-else class="text-muted-foreground">
                Нет данных за {{ prevMonthName }}
              </span>
            </p>
          </CardContent>
        </Card>
        <Card size="sm">
          <CardHeader>
            <CardTitle class="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <span class="inline-block size-2.5 rounded-full bg-destructive" />
              Расходы за месяц
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p class="text-2xl font-semibold tabular-nums">
              {{ formatMoney(summary.month_expense) }}
            </p>
            <p class="mt-1 flex items-center gap-1 text-xs">
              <template v-if="expenseDelta">
                <ArrowUpRightIcon
                  v-if="expenseDelta.dir === 'up'"
                  class="size-3.5 shrink-0"
                  :class="toneClass(false, expenseDelta.dir)"
                  data-icon
                />
                <ArrowDownRightIcon
                  v-else-if="expenseDelta.dir === 'down'"
                  class="size-3.5 shrink-0"
                  :class="toneClass(false, expenseDelta.dir)"
                  data-icon
                />
                <span class="font-medium" :class="toneClass(false, expenseDelta.dir)">
                  {{ expenseDelta.text }}
                </span>
                <span class="text-muted-foreground">к {{ prevMonthName }}</span>
              </template>
              <span v-else class="text-muted-foreground">
                Нет данных за {{ prevMonthName }}
              </span>
            </p>
          </CardContent>
        </Card>
        <Card size="sm">
          <CardHeader>
            <CardTitle class="text-sm font-medium text-muted-foreground">
              Баланс месяца
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p
              class="text-2xl font-semibold tabular-nums"
              :class="summary.month_balance >= 0 ? 'text-chart-1' : 'text-destructive'"
            >
              {{ formatMoney(summary.month_balance) }}
            </p>
            <p class="mt-1 flex items-center gap-1 text-xs">
              <template v-if="balanceDelta">
                <ArrowUpRightIcon
                  v-if="balanceDelta.dir === 'up'"
                  class="size-3.5 shrink-0"
                  :class="toneClass(true, balanceDelta.dir)"
                  data-icon
                />
                <ArrowDownRightIcon
                  v-else-if="balanceDelta.dir === 'down'"
                  class="size-3.5 shrink-0"
                  :class="toneClass(true, balanceDelta.dir)"
                  data-icon
                />
                <span class="font-medium" :class="toneClass(true, balanceDelta.dir)">
                  {{ balanceDelta.text }}
                </span>
                <span class="text-muted-foreground">к {{ prevMonthName }}</span>
              </template>
              <span v-else class="text-muted-foreground">
                Нет данных за {{ prevMonthName }}
              </span>
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Динамика за 12 месяцев</CardTitle>
          <CardDescription>
            Доходы и расходы по месяцам
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ChartCanvas :config="chartConfig" class="h-80 w-full" />
        </CardContent>
      </Card>

      <div class="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Расходы по категориям</CardTitle>
          </CardHeader>
          <CardContent>
            <Empty v-if="expenseByCategory.length === 0" class="py-4">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <InboxIcon />
                </EmptyMedia>
                <EmptyTitle>Нет расходов</EmptyTitle>
                <EmptyDescription>
                  За выбранный месяц расходов не зафиксировано
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
            <ChartCanvas v-else :config="expensePieConfig" class="h-72 w-full" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Доходы по категориям</CardTitle>
          </CardHeader>
          <CardContent>
            <Empty v-if="incomeByCategory.length === 0" class="py-4">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <InboxIcon />
                </EmptyMedia>
                <EmptyTitle>Нет доходов</EmptyTitle>
                <EmptyDescription>
                  За выбранный месяц доходов не зафиксировано
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
            <ChartCanvas v-else :config="incomePieConfig" class="h-72 w-full" />
          </CardContent>
        </Card>
      </div>

      <!-- min-w-0 обязателен: без него широкий стол table раздувает grid-трек -->
      <div class="min-w-0 rounded-xl border bg-card shadow-sm">
        <Table class="min-w-[640px]">
          <TableHeader>
            <TableRow>
              <TableHead>Дата</TableHead>
              <TableHead>Описание</TableHead>
              <TableHead>Категория</TableHead>
              <TableHead>Счёт</TableHead>
              <TableHead class="text-right">
                Сумма
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <template v-if="recent.length === 0">
              <TableEmpty :colspan="5">
                <span class="text-muted-foreground text-sm">Операций пока нет</span>
              </TableEmpty>
            </template>
            <TableRow v-for="item in recent" :key="item.id">
              <TableCell class="whitespace-nowrap">{{ formatDate(item.date) }}</TableCell>
              <TableCell>{{ item.description || '—' }}</TableCell>
              <TableCell>{{ categoryName.get(item.category_id) ?? '—' }}</TableCell>
              <TableCell>{{ accountName.get(item.account_id) ?? '—' }}</TableCell>
              <TableCell class="text-right font-medium tabular-nums" :class="amountClass(item.type)">
                {{ item.type === 'expense' ? '−' : '+' }}{{ formatMoney(item.amount) }}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>
    </template>
  </div>
</template>