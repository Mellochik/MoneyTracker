<script setup lang="ts">
import { toast } from 'vue-sonner'
import { PencilIcon, PlusIcon, Trash2Icon } from '@lucide/vue'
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
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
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
import { Skeleton } from '@/components/ui/skeleton'
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet'

import {
  accountsApi,
  categoriesApi,
  errorMessage,
  transactionsApi,
} from '@/lib/api'
import type { Account, Category, Transaction, TransactionType } from '@/lib/api'
import { formatDate, formatMoney } from '@/lib/format'
import { amountClass } from '@/lib/labels'

const PAGE_SIZE = 10

const categories = ref<Category[]>([])
const accounts = ref<Account[]>([])
const loading = ref(true)

const accountName = computed(() => new Map(accounts.value.map(a => [a.id, a.name])))
const incomeCategories = computed(() => categories.value.filter(c => c.type === 'income'))
const expenseCategories = computed(() => categories.value.filter(c => c.type === 'expense'))

async function load(): Promise<void> {
  loading.value = true
  try {
    const [categoryList, accountList] = await Promise.all([categoriesApi.list(), accountsApi.list()])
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

interface CategoryForm {
  name: string
  type: TransactionType
}

const dialogOpen = ref(false)
const editing = ref<Category | null>(null)
const submitting = ref(false)
const form = reactive<CategoryForm>({ name: '', type: 'expense' })
const errors = reactive({ name: '' })

function openCreate(type: TransactionType = 'expense'): void {
  editing.value = null
  form.name = ''
  form.type = type
  errors.name = ''
  dialogOpen.value = true
}

function openEdit(category: Category): void {
  editing.value = category
  form.name = category.name
  form.type = category.type
  errors.name = ''
  dialogOpen.value = true
}

function validate(): boolean {
  errors.name = form.name.trim() ? '' : 'Укажите название категории'
  return !errors.name
}

async function submit(): Promise<void> {
  if (!validate()) return
  submitting.value = true
  try {
    if (editing.value) {
      await categoriesApi.update(editing.value.id, { name: form.name.trim(), type: form.type })
      toast.success('Категория обновлена')
    }
    else {
      await categoriesApi.create({ name: form.name.trim(), type: form.type })
      toast.success('Категория добавлена')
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

// --- Детали категории ---

const detailTarget = ref<Category | null>(null)
const detailTransactions = ref<Transaction[]>([])
const detailLoading = ref(false)

async function openDetail(category: Category): Promise<void> {
  detailTarget.value = category
  detailTransactions.value = []
  detailLoading.value = true
  try {
    const page = await transactionsApi.list({ category_id: category.id }, 1, PAGE_SIZE)
    detailTransactions.value = page.items
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
  finally {
    detailLoading.value = false
  }
}

function closeDetail(): void {
  detailTarget.value = null
  detailTransactions.value = []
}

// --- Удаление ---

const deleteTarget = ref<Category | null>(null)
const deleting = ref(false)

function onDialogOpen(open: boolean): void {
  if (!open) deleteTarget.value = null
}

async function confirmDelete(): Promise<void> {
  const target = deleteTarget.value
  if (!target) return
  deleting.value = true
  try {
    await categoriesApi.remove(target.id)
    toast.success('Категория удалена')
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

function typeBadgeVariant(type: TransactionType): 'default' | 'secondary' {
  return type === 'income' ? 'default' : 'secondary'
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
          Категории
        </h1>
        <p class="text-muted-foreground text-sm">
          Группы для доходов и расходов
        </p>
      </div>
      <Button @click="openCreate()">
        <PlusIcon data-icon />
        Добавить
      </Button>
    </div>

    <template v-if="loading">
      <div class="grid gap-4 lg:grid-cols-2">
        <Skeleton class="h-72 rounded-xl" />
        <Skeleton class="h-72 rounded-xl" />
      </div>
    </template>

    <div v-else class="grid gap-4 lg:grid-cols-2">
      <Card size="sm">
        <CardHeader>
          <CardTitle>Доходы</CardTitle>
          <CardDescription>
            Категории для поступления денег
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Empty v-if="incomeCategories.length === 0">
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <PlusIcon />
              </EmptyMedia>
              <EmptyTitle>Категорий нет</EmptyTitle>
              <EmptyDescription>
                Добавьте категорию доходов
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
          <ul v-else class="divide-y">
            <li
              v-for="category in incomeCategories"
              :key="category.id"
              class="flex items-center justify-between gap-2 py-2"
            >
              <button
                type="button"
                class="truncate text-left text-sm font-medium hover:underline"
                @click="openDetail(category)"
              >
                {{ category.name }}
              </button>
              <div class="flex shrink-0 items-center gap-1">
                <Button variant="ghost" size="icon-sm" @click="openEdit(category)">
                  <PencilIcon data-icon />
                  <span class="sr-only">Изменить</span>
                </Button>
                <Button variant="ghost" size="icon-sm" @click="deleteTarget = category">
                  <Trash2Icon data-icon />
                  <span class="sr-only">Удалить</span>
                </Button>
              </div>
            </li>
          </ul>
        </CardContent>
      </Card>

      <Card size="sm">
        <CardHeader>
          <CardTitle>Расходы</CardTitle>
          <CardDescription>
            Категории для трат
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Empty v-if="expenseCategories.length === 0">
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <PlusIcon />
              </EmptyMedia>
              <EmptyTitle>Категорий нет</EmptyTitle>
              <EmptyDescription>
                Добавьте категорию расходов
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
          <ul v-else class="divide-y">
            <li
              v-for="category in expenseCategories"
              :key="category.id"
              class="flex items-center justify-between gap-2 py-2"
            >
              <button
                type="button"
                class="truncate text-left text-sm font-medium hover:underline"
                @click="openDetail(category)"
              >
                {{ category.name }}
              </button>
              <div class="flex shrink-0 items-center gap-1">
                <Button variant="ghost" size="icon-sm" @click="openEdit(category)">
                  <PencilIcon data-icon />
                  <span class="sr-only">Изменить</span>
                </Button>
                <Button variant="ghost" size="icon-sm" @click="deleteTarget = category">
                  <Trash2Icon data-icon />
                  <span class="sr-only">Удалить</span>
                </Button>
              </div>
            </li>
          </ul>
        </CardContent>
      </Card>
    </div>

    <Dialog v-model:open="dialogOpen">
      <DialogContent class="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle>
            {{ editing ? 'Изменить категорию' : 'Новая категория' }}
          </DialogTitle>
          <DialogDescription>
            Название и тип категории
          </DialogDescription>
        </DialogHeader>
        <form class="flex flex-col gap-4" @submit.prevent="submit">
          <FieldGroup>
            <Field data-orientation="vertical" :data-invalid="errors.name ? 'true' : undefined">
              <FieldLabel for="category-name">
                Название
              </FieldLabel>
              <Input
                id="category-name"
                type="text"
                placeholder="Например, Транспорт"
                :model-value="form.name"
                :aria-invalid="errors.name ? 'true' : undefined"
                @update:model-value="form.name = String($event)"
              />
              <FieldError v-if="errors.name" :errors="[errors.name]" />
            </Field>
            <Field>
              <FieldLabel>Тип</FieldLabel>
              <div class="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  class="flex-1"
                  :class="form.type === 'income' ? 'border-chart-1 text-chart-1' : ''"
                  @click="form.type = 'income'"
                >
                  Доход
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  class="flex-1"
                  :class="form.type === 'expense' ? 'border-destructive text-destructive' : ''"
                  @click="form.type = 'expense'"
                >
                  Расход
                </Button>
              </div>
            </Field>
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

    <Sheet :open="detailTarget !== null" @update:open="closeDetail">
      <SheetContent class="sm:max-w-md">
        <SheetHeader>
          <SheetTitle>
            {{ detailTarget?.name ?? 'Категория' }}
          </SheetTitle>
          <SheetDescription>
            Последние операции по категории
          </SheetDescription>
        </SheetHeader>
        <div class="flex-1 overflow-y-auto px-4">
          <div v-if="detailTarget" class="mb-3">
            <Badge :variant="typeBadgeVariant(detailTarget.type)">
              {{ typeLabel(detailTarget.type) }}
            </Badge>
          </div>
          <template v-if="detailLoading">
            <div class="flex flex-col gap-2">
              <Skeleton v-for="i in 4" :key="i" class="h-14 rounded-lg" />
            </div>
          </template>
          <Empty v-else-if="detailTransactions.length === 0">
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <PlusIcon />
              </EmptyMedia>
              <EmptyTitle>Операций нет</EmptyTitle>
              <EmptyDescription>
                По этой категории ещё не было операций
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
          <ul v-else class="divide-y">
            <li v-for="item in detailTransactions" :key="item.id" class="flex items-center justify-between gap-2 py-2.5">
              <div class="min-w-0">
                <div class="truncate text-sm font-medium">
                  {{ item.description || typeLabel(item.type) }}
                </div>
                <div class="text-muted-foreground text-xs">
                  {{ formatDate(item.date) }} · {{ accountName.get(item.account_id) ?? '—' }}
                </div>
              </div>
              <div
                class="shrink-0 text-sm font-medium tabular-nums"
                :class="amountClass(item.type)"
              >
                {{ item.type === 'expense' ? '−' : '+' }}{{ formatMoney(item.amount) }}
              </div>
            </li>
          </ul>
        </div>
        <SheetFooter>
          <SheetClose as-child>
            <Button variant="outline">
              Закрыть
            </Button>
          </SheetClose>
        </SheetFooter>
      </SheetContent>
    </Sheet>

    <AlertDialog :open="deleteTarget !== null" @update:open="onDialogOpen">
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>
            Удалить категорию?
          </AlertDialogTitle>
          <AlertDialogDescription>
            <template v-if="deleteTarget">
              Категория «{{ deleteTarget.name }}» будет удалена. Если есть операции
              с этой категорией, сервер запретит удаление.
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