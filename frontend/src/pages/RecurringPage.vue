<script setup lang="ts">
import { toast } from 'vue-sonner'
import { PencilIcon, PlusIcon, RefreshCwIcon, Trash2Icon } from '@lucide/vue'
import { computed, onMounted, reactive, ref } from 'vue'

import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Field, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'

import {
  accountsApi,
  categoriesApi,
  errorMessage,
  recurringApi,
} from '@/lib/api'
import type { Account, Category, Frequency, RecurringRule, TransactionType } from '@/lib/api'
import { formatDate, formatMoney, todayIso } from '@/lib/format'
import { amountClass, FREQUENCY_LABELS } from '@/lib/labels'

const rules = ref<RecurringRule[]>([])
const categories = ref<Category[]>([])
const accounts = ref<Account[]>([])
const loading = ref(true)

const categoryName = computed(() => new Map(categories.value.map(c => [c.id, c.name])))

async function load(): Promise<void> {
  loading.value = true
  try {
    const [ruleList, categoryList, accountList] = await Promise.all([
      recurringApi.list(),
      categoriesApi.list(),
      accountsApi.list(),
    ])
    rules.value = ruleList
    categories.value = categoryList
    accounts.value = accountList
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
  finally {
    loading.value = false
  }
}

onMounted(load)

// --- Форма ---

interface RecurringForm {
  type: TransactionType
  amount: string
  frequency: Frequency
  startDate: string
  endDate: string
  categoryId: string
  accountId: string
}

const dialogOpen = ref(false)
const editing = ref<RecurringRule | null>(null)
const submitting = ref(false)
const form = reactive<RecurringForm>({
  type: 'expense',
  amount: '',
  frequency: 'monthly',
  startDate: todayIso(),
  endDate: '',
  categoryId: '',
  accountId: '',
})
const errors = reactive({
  amount: '',
  startDate: '',
  endDate: '',
  categoryId: '',
  accountId: '',
})

const formCategories = computed(() => categories.value.filter(c => c.type === form.type))

function openCreate(): void {
  editing.value = null
  form.type = 'expense'
  form.amount = ''
  form.frequency = 'monthly'
  form.startDate = todayIso()
  form.endDate = ''
  form.categoryId = ''
  form.accountId = ''
  clearErrors()
  dialogOpen.value = true
}

function openEdit(rule: RecurringRule): void {
  editing.value = rule
  form.type = rule.type
  form.amount = String(rule.amount)
  form.frequency = rule.frequency
  form.startDate = rule.start_date
  form.endDate = rule.end_date ?? ''
  form.categoryId = String(rule.category_id)
  form.accountId = String(rule.account_id)
  clearErrors()
  dialogOpen.value = true
}

function clearErrors(): void {
  errors.amount = ''
  errors.startDate = ''
  errors.endDate = ''
  errors.categoryId = ''
  errors.accountId = ''
}

function onFormType(value: unknown): void {
  if (value === 'income' || value === 'expense') {
    form.type = value
    if (form.categoryId && !formCategories.value.some(c => c.id === Number(form.categoryId))) {
      form.categoryId = ''
    }
  }
}

function validate(): boolean {
  clearErrors()

  const amount = Number(form.amount.trim().replace(/\s/g, '').replace(',', '.'))
  if (!Number.isFinite(amount) || amount <= 0) {
    errors.amount = 'Укажите сумму больше нуля'
  }
  if (!form.startDate) {
    errors.startDate = 'Укажите дату начала'
  }
  if (form.endDate && form.startDate && form.endDate < form.startDate) {
    errors.endDate = 'Дата окончания раньше даты начала'
  }
  if (!form.categoryId) {
    errors.categoryId = 'Выберите категорию'
  }
  if (!form.accountId) {
    errors.accountId = 'Выберите счёт'
  }
  return !errors.amount && !errors.startDate && !errors.endDate && !errors.categoryId && !errors.accountId
}

async function submit(): Promise<void> {
  if (!validate()) return
  submitting.value = true
  const input = {
    type: form.type,
    amount: Number(form.amount.trim().replace(/\s/g, '').replace(',', '.')),
    frequency: form.frequency,
    start_date: form.startDate,
    end_date: form.endDate || null,
    category_id: Number(form.categoryId),
    account_id: Number(form.accountId),
  }
  try {
    if (editing.value) {
      await recurringApi.update(editing.value.id, input)
      toast.success('Правило обновлено')
    }
    else {
      await recurringApi.create(input)
      toast.success('Правило создано')
    }
    dialogOpen.value = false
    await load()
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
  finally {
    submitting.value = false
  }
}

// --- Удаление ---

const deleteTarget = ref<RecurringRule | null>(null)
const deleting = ref(false)

function onDialogOpen(open: boolean): void {
  if (!open) deleteTarget.value = null
}

async function confirmDelete(): Promise<void> {
  const target = deleteTarget.value
  if (!target) return
  deleting.value = true
  try {
    await recurringApi.remove(target.id)
    toast.success('Правило удалено')
    deleteTarget.value = null
    await load()
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
  finally {
    deleting.value = false
  }
}

function typeLabel(type: TransactionType): string {
  return type === 'income' ? 'Доход' : 'Расход'
}
</script>

<template>
  <div class="grid gap-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-semibold tracking-tight">
          Повторяющиеся
        </h1>
        <p class="text-muted-foreground text-sm">
          Правила регулярных доходов и расходов
        </p>
      </div>
      <Button @click="openCreate">
        <PlusIcon data-icon />
        Добавить
      </Button>
    </div>

    <!-- min-w-0 обязателен: без него широкий стол table раздувает grid-трек -->
    <div class="min-w-0 rounded-xl border bg-card shadow-sm">
      <Table class="min-w-[760px]">
        <TableHeader>
          <TableRow>
            <TableHead>Тип</TableHead>
            <TableHead>Описание</TableHead>
            <TableHead>Периодичность</TableHead>
            <TableHead>Действует</TableHead>
            <TableHead>Последняя операция</TableHead>
            <TableHead class="text-right">
              Сумма
            </TableHead>
            <TableHead class="w-0" />
          </TableRow>
        </TableHeader>
        <TableBody>
          <template v-if="loading">
            <TableRow v-for="i in 3" :key="i">
              <TableCell colspan="7">
                <Skeleton class="h-5 w-full" />
              </TableCell>
            </TableRow>
          </template>
          <template v-else-if="rules.length === 0">
            <TableRow>
              <TableCell colspan="7" class="py-10">
                <Empty>
                  <EmptyHeader>
                    <EmptyMedia variant="icon">
                      <RefreshCwIcon />
                    </EmptyMedia>
                    <EmptyTitle>Правил нет</EmptyTitle>
                    <EmptyDescription>
                      Создайте правило, чтобы операции добавлялись автоматически
                    </EmptyDescription>
                  </EmptyHeader>
                </Empty>
              </TableCell>
            </TableRow>
          </template>
          <TableRow v-for="rule in rules" v-else :key="rule.id">
            <TableCell>
              <Badge :variant="rule.type === 'income' ? 'default' : 'secondary'">
                {{ typeLabel(rule.type) }}
              </Badge>
            </TableCell>
            <TableCell>
              {{ categoryName.get(rule.category_id) ?? '—' }}
            </TableCell>
            <TableCell>{{ FREQUENCY_LABELS[rule.frequency] }}</TableCell>
            <TableCell class="whitespace-nowrap text-sm">
              с {{ formatDate(rule.start_date) }}
              <template v-if="rule.end_date">
                по {{ formatDate(rule.end_date) }}
              </template>
            </TableCell>
            <TableCell class="whitespace-nowrap text-sm">
              {{ rule.last_generated ? formatDate(rule.last_generated) : '—' }}
            </TableCell>
            <TableCell class="text-right font-medium whitespace-nowrap tabular-nums" :class="amountClass(rule.type)">
              {{ rule.type === 'expense' ? '−' : '+' }}{{ formatMoney(rule.amount) }}
            </TableCell>
            <TableCell class="w-0">
              <div class="flex justify-end gap-1">
                <Button variant="ghost" size="icon-sm" @click="openEdit(rule)">
                  <PencilIcon data-icon />
                  <span class="sr-only">Изменить</span>
                </Button>
                <Button variant="ghost" size="icon-sm" @click="deleteTarget = rule">
                  <Trash2Icon data-icon />
                  <span class="sr-only">Удалить</span>
                </Button>
              </div>
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>

    <Dialog v-model:open="dialogOpen">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>
            {{ editing ? 'Изменить правило' : 'Новое правило' }}
          </DialogTitle>
          <DialogDescription>
            Операции по правилу создаются автоматически
          </DialogDescription>
        </DialogHeader>
        <form class="flex flex-col gap-4" @submit.prevent="submit">
          <FieldGroup>
            <Field>
              <FieldLabel>Тип</FieldLabel>
              <div class="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  class="flex-1"
                  :class="form.type === 'income' ? 'border-chart-1 text-chart-1' : ''"
                  @click="onFormType('income')"
                >
                  Доход
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  class="flex-1"
                  :class="form.type === 'expense' ? 'border-destructive text-destructive' : ''"
                  @click="onFormType('expense')"
                >
                  Расход
                </Button>
              </div>
            </Field>
            <Field data-orientation="vertical" :data-invalid="errors.amount ? 'true' : undefined">
              <FieldLabel for="recurring-amount">
                Сумма, ₽
              </FieldLabel>
              <Input
                id="recurring-amount"
                type="text"
                inputmode="decimal"
                placeholder="0,00"
                :model-value="form.amount"
                :aria-invalid="errors.amount ? 'true' : undefined"
                @update:model-value="form.amount = String($event)"
              />
              <FieldError v-if="errors.amount" :errors="[errors.amount]" />
            </Field>
            <Field>
              <FieldLabel>Периодичность</FieldLabel>
              <Select v-model="form.frequency">
                <SelectTrigger class="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="weekly">
                    Еженедельно
                  </SelectItem>
                  <SelectItem value="monthly">
                    Ежемесячно
                  </SelectItem>
                  <SelectItem value="yearly">
                    Ежегодно
                  </SelectItem>
                </SelectContent>
              </Select>
            </Field>
            <div class="grid grid-cols-2 gap-4">
              <Field data-orientation="vertical" :data-invalid="errors.startDate ? 'true' : undefined">
                <FieldLabel for="recurring-start">
                  Начало
                </FieldLabel>
                <Input
                  id="recurring-start"
                  type="date"
                  :model-value="form.startDate"
                  :aria-invalid="errors.startDate ? 'true' : undefined"
                  @update:model-value="form.startDate = String($event)"
                />
                <FieldError v-if="errors.startDate" :errors="[errors.startDate]" />
              </Field>
              <Field data-orientation="vertical" :data-invalid="errors.endDate ? 'true' : undefined">
                <FieldLabel for="recurring-end">
                  Окончание
                </FieldLabel>
                <Input
                  id="recurring-end"
                  type="date"
                  :model-value="form.endDate"
                  :aria-invalid="errors.endDate ? 'true' : undefined"
                  @update:model-value="form.endDate = String($event)"
                />
                <FieldError v-if="errors.endDate" :errors="[errors.endDate]" />
              </Field>
            </div>
            <div class="grid grid-cols-2 gap-4">
              <Field :data-invalid="errors.categoryId ? 'true' : undefined">
                <FieldLabel>Категория</FieldLabel>
                <Select v-model="form.categoryId">
                  <SelectTrigger class="w-full">
                    <SelectValue placeholder="Выберите" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="category in formCategories" :key="category.id" :value="String(category.id)">
                      {{ category.name }}
                    </SelectItem>
                  </SelectContent>
                </Select>
                <FieldError v-if="errors.categoryId" :errors="[errors.categoryId]" />
              </Field>
              <Field :data-invalid="errors.accountId ? 'true' : undefined">
                <FieldLabel>Счёт</FieldLabel>
                <Select v-model="form.accountId">
                  <SelectTrigger class="w-full">
                    <SelectValue placeholder="Выберите" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="account in accounts" :key="account.id" :value="String(account.id)">
                      {{ account.name }}
                    </SelectItem>
                  </SelectContent>
                </Select>
                <FieldError v-if="errors.accountId" :errors="[errors.accountId]" />
              </Field>
            </div>
          </FieldGroup>
          <DialogFooter>
            <Button type="button" variant="outline" @click="dialogOpen = false">
              Отмена
            </Button>
            <Button type="submit" :disabled="submitting">
              {{ submitting ? 'Сохранение…' : 'Сохранить' }}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>

    <AlertDialog :open="deleteTarget !== null" @update:open="onDialogOpen">
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>
            Удалить правило?
          </AlertDialogTitle>
          <AlertDialogDescription>
            <template v-if="deleteTarget">
              Правило «{{ FREQUENCY_LABELS[deleteTarget.frequency] }}» на сумму
              {{ formatMoney(deleteTarget.amount) }} будет удалено. Уже созданные
              операции останутся на месте.
            </template>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>
            Отмена
          </AlertDialogCancel>
          <Button variant="destructive" :disabled="deleting" @click="confirmDelete">
            {{ deleting ? 'Удаление…' : 'Удалить' }}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  </div>
</template>