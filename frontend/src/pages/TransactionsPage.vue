<script setup lang="ts">
import { toast } from 'vue-sonner'
import {
  CameraIcon,
  InboxIcon,
  PaperclipIcon,
  PencilIcon,
  PlusIcon,
  Trash2Icon,
  XIcon,
} from '@lucide/vue'
import { computed, onMounted, reactive, ref, watch } from 'vue'

import AttachmentsDialog from '@/components/AttachmentsDialog.vue'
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
import { Card, CardContent } from '@/components/ui/card'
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
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'

import {
  accountsApi,
  categoriesApi,
  errorMessage,
  transactionsApi,
} from '@/lib/api'
import type { Account, Category, Transaction, TransactionType } from '@/lib/api'
import { formatDate, formatMoney, todayIso } from '@/lib/format'
import { amountClass, TYPE_LABELS } from '@/lib/labels'

const PAGE_SIZE = 20
const ALL = 'all'

const typeFilter = ref<string>(ALL)
const categoryFilter = ref<string>(ALL)
const accountFilter = ref<string>(ALL)
const dateFrom = ref('')
const dateTo = ref('')

const items = ref<Transaction[]>([])
const total = ref(0)
const page = ref(1)
const loading = ref(true)

const categories = ref<Category[]>([])
const accounts = ref<Account[]>([])

const categoryName = computed(() => new Map(categories.value.map(c => [c.id, c.name])))
const accountName = computed(() => new Map(accounts.value.map(a => [a.id, a.name])))

const filtersActive = computed(
  () =>
    typeFilter.value !== ALL
    || categoryFilter.value !== ALL
    || accountFilter.value !== ALL
    || dateFrom.value !== ''
    || dateTo.value !== '',
)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
const rangeStart = computed(() => (total.value === 0 ? 0 : (page.value - 1) * PAGE_SIZE + 1))
const rangeEnd = computed(() => Math.min(page.value * PAGE_SIZE, total.value))

function activeFilters() {
  return {
    type: typeFilter.value === ALL ? undefined : (typeFilter.value as TransactionType),
    category_id: categoryFilter.value === ALL ? undefined : Number(categoryFilter.value),
    account_id: accountFilter.value === ALL ? undefined : Number(accountFilter.value),
    date_from: dateFrom.value || undefined,
    date_to: dateTo.value || undefined,
  }
}

async function load(): Promise<void> {
  loading.value = true
  try {
    const data = await transactionsApi.list(activeFilters(), page.value, PAGE_SIZE)
    items.value = data.items
    total.value = data.total
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
  finally {
    loading.value = false
  }
}

watch([typeFilter, categoryFilter, accountFilter, dateFrom, dateTo], () => {
  page.value = 1
  load()
})

watch(page, load)

function resetFilters(): void {
  typeFilter.value = ALL
  categoryFilter.value = ALL
  accountFilter.value = ALL
  dateFrom.value = ''
  dateTo.value = ''
}

// --- Форма добавления/редактирования ---

interface TransactionForm {
  type: TransactionType
  amount: string
  date: string
  categoryId: string
  accountId: string
  description: string
}

const dialogOpen = ref(false)
const editing = ref<Transaction | null>(null)
const submitting = ref(false)
const form = reactive<TransactionForm>({
  type: 'expense',
  amount: '',
  date: todayIso(),
  categoryId: '',
  accountId: '',
  description: '',
})
const errors = reactive({
  amount: '',
  date: '',
  categoryId: '',
  accountId: '',
})

const formCategories = computed(() => categories.value.filter(c => c.type === form.type))

function onFormType(value: unknown): void {
  if (value === 'income' || value === 'expense') {
    form.type = value
  }
}

function openCreate(): void {
  clearPendingPhotos()
  editing.value = null
  form.type = 'expense'
  form.amount = ''
  form.date = todayIso()
  form.categoryId = ''
  form.accountId = ''
  form.description = ''
  errors.amount = ''
  errors.date = ''
  errors.categoryId = ''
  errors.accountId = ''
  dialogOpen.value = true
}

function openEdit(transaction: Transaction): void {
  clearPendingPhotos()
  editing.value = transaction
  form.type = transaction.type
  form.amount = String(transaction.amount)
  form.date = transaction.date
  form.categoryId = String(transaction.category_id)
  form.accountId = String(transaction.account_id)
  form.description = transaction.description ?? ''
  errors.amount = ''
  errors.date = ''
  errors.categoryId = ''
  errors.accountId = ''
  dialogOpen.value = true
}

watch(
  () => form.type,
  () => {
    if (form.categoryId && !formCategories.value.some(c => c.id === Number(form.categoryId))) {
      form.categoryId = ''
    }
  },
)

function validate(): boolean {
  errors.amount = ''
  errors.date = ''
  errors.categoryId = ''
  errors.accountId = ''

  const amount = Number(form.amount.trim().replace(/\s/g, '').replace(',', '.'))
  if (!Number.isFinite(amount) || amount <= 0) {
    errors.amount = 'Укажите сумму больше нуля'
  }
  if (!form.date) {
    errors.date = 'Укажите дату'
  }
  if (!form.categoryId) {
    errors.categoryId = 'Выберите категорию'
  }
  if (!form.accountId) {
    errors.accountId = 'Выберите счёт'
  }
  return !errors.amount && !errors.date && !errors.categoryId && !errors.accountId
}

// --- Фото операции ---
// У существующей операции id уже есть — фото грузятся сразу.
// У новой id ещё нет, поэтому файлы ставятся в очередь с локальным
// превью и грузятся после создания операции (см. submit()).
const photoInput = ref<HTMLInputElement | null>(null)
const uploadingPhoto = ref(false)
const pendingPhotos = ref<{ file: File; url: string }[]>([])
/** Бэкенд принимает файлы до 10 МБ (JPEG/PNG/WebP) */
const MAX_PHOTO_SIZE = 10 * 1024 * 1024
const PHOTO_TYPES = ['image/jpeg', 'image/png', 'image/webp']

function pickPhoto(): void {
  photoInput.value?.click()
}

function clearPendingPhotos(): void {
  pendingPhotos.value.forEach((p) => URL.revokeObjectURL(p.url))
  pendingPhotos.value = []
}

// При закрытии диалога освобождаем object URL отложенных превью
watch(dialogOpen, (open) => {
  if (!open) clearPendingPhotos()
})

async function onPhotoChange(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = '' // сброс, чтобы повторный выбор того же файла дал change
  const transaction = editing.value
  uploadingPhoto.value = true
  let attached = 0
  for (const file of files) {
    if (!PHOTO_TYPES.includes(file.type)) {
      toast.error(`Файл «${file.name}» не подходит: нужен JPEG, PNG или WebP`)
      continue
    }
    if (file.size > MAX_PHOTO_SIZE) {
      toast.error(`Файл «${file.name}» слишком большой: максимум 10 МБ`)
      continue
    }
    if (transaction) {
      try {
        const attachment = await transactionsApi.uploadAttachment(transaction.id, file)
        // Мутируем операцию в списке — диалог и строка таблицы обновятся сразу
        transaction.attachments.push(attachment)
        attached += 1
      }
      catch (error) {
        toast.error(errorMessage(error))
      }
    }
    else {
      // Новая операция: превью локальное (object URL), загрузка — после сохранения
      pendingPhotos.value.push({ file, url: URL.createObjectURL(file) })
    }
  }
  if (attached) {
    toast.success(attached === 1 ? 'Фото прикреплено' : `Прикреплено фото: ${attached}`)
  }
  uploadingPhoto.value = false
}

function removePendingPhoto(index: number): void {
  const item = pendingPhotos.value[index]
  if (!item) return
  URL.revokeObjectURL(item.url)
  pendingPhotos.value.splice(index, 1)
}

async function removePhoto(id: number): Promise<void> {
  const transaction = editing.value
  if (!transaction) return
  try {
    await transactionsApi.deleteAttachment(id)
    const index = transaction.attachments.findIndex((a) => a.id === id)
    if (index >= 0) transaction.attachments.splice(index, 1)
    toast.success('Фото удалено')
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
}

/** Загружает очередь отложенных фото; возвращает имена неудачных файлов. */
async function uploadPendingPhotos(transactionId: number): Promise<string[]> {
  const failed: string[] = []
  for (const p of pendingPhotos.value) {
    try {
      await transactionsApi.uploadAttachment(transactionId, p.file)
    }
    catch {
      failed.push(p.file.name)
    }
  }
  return failed
}

// --- Просмотр фото операции из списка ---

const galleryOpen = ref(false)
const galleryTarget = ref<Transaction | null>(null)

function openGallery(transaction: Transaction): void {
  galleryTarget.value = transaction
  galleryOpen.value = true
}

async function submit(): Promise<void> {
  if (!validate()) return
  submitting.value = true
  const input = {
    type: form.type,
    amount: Number(form.amount.trim().replace(/\s/g, '').replace(',', '.')),
    date: form.date,
    description: form.description.trim() || null,
    category_id: Number(form.categoryId),
    account_id: Number(form.accountId),
  }
  try {
    if (editing.value) {
      await transactionsApi.update(editing.value.id, input)
      toast.success('Операция обновлена')
    }
    else {
      const created = await transactionsApi.create(input)
      const failed = await uploadPendingPhotos(created.id)
      if (failed.length) {
        toast.warning(`Операция добавлена, но фото не загружены: ${failed.join(', ')}`)
      }
      else {
        toast.success('Операция добавлена')
      }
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

const deleteTarget = ref<Transaction | null>(null)
const deleting = ref(false)

function onDialogOpen(open: boolean): void {
  if (!open) deleteTarget.value = null
}

async function confirmDelete(): Promise<void> {
  const target = deleteTarget.value
  if (!target) return
  deleting.value = true
  try {
    await transactionsApi.remove(target.id)
    toast.success('Операция удалена')
    deleteTarget.value = null
    if (items.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    else {
      await load()
    }
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
  finally {
    deleting.value = false
  }
}

onMounted(async () => {
  try {
    const [categoryList, accountList] = await Promise.all([categoriesApi.list(), accountsApi.list()])
    categories.value = categoryList
    accounts.value = accountList
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
  await load()
})
</script>

<template>
  <div class="grid gap-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-semibold tracking-tight">
          Операции
        </h1>
        <p class="text-muted-foreground text-sm">
          Все доходы и расходы
        </p>
      </div>
      <Button @click="openCreate">
        <PlusIcon data-icon />
        Добавить
      </Button>
    </div>

    <Card size="sm">
      <CardContent class="flex flex-col gap-4 sm:flex-row sm:flex-wrap sm:items-end">
        <Field class="w-full sm:w-auto">
          <FieldLabel>Тип</FieldLabel>
          <ToggleGroup :model-value="typeFilter" type="single" @update:model-value="typeFilter = ($event && String($event)) || ALL">
            <ToggleGroupItem value="all">
              Все
            </ToggleGroupItem>
            <ToggleGroupItem value="income">
              Доходы
            </ToggleGroupItem>
            <ToggleGroupItem value="expense">
              Расходы
            </ToggleGroupItem>
          </ToggleGroup>
        </Field>
        <Field class="w-full sm:w-44">
          <FieldLabel>Категория</FieldLabel>
          <Select v-model="categoryFilter">
            <SelectTrigger class="w-full">
              <SelectValue placeholder="Все категории" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem :value="ALL">
                Все категории
              </SelectItem>
              <SelectItem v-for="category in categories" :key="category.id" :value="String(category.id)">
                {{ category.name }}
              </SelectItem>
            </SelectContent>
          </Select>
        </Field>
        <Field class="w-full sm:w-44">
          <FieldLabel>Счёт</FieldLabel>
          <Select v-model="accountFilter">
            <SelectTrigger class="w-full">
              <SelectValue placeholder="Все счета" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem :value="ALL">
                Все счета
              </SelectItem>
              <SelectItem v-for="account in accounts" :key="account.id" :value="String(account.id)">
                {{ account.name }}
              </SelectItem>
            </SelectContent>
          </Select>
        </Field>
        <Field class="w-full sm:w-40">
          <FieldLabel>Дата с</FieldLabel>
          <Input type="date" :model-value="dateFrom" @update:model-value="dateFrom = String($event)" />
        </Field>
        <Field class="w-full sm:w-40">
          <FieldLabel>Дата по</FieldLabel>
          <Input type="date" :model-value="dateTo" @update:model-value="dateTo = String($event)" />
        </Field>
        <Button v-if="filtersActive" variant="ghost" @click="resetFilters">
          Сбросить
        </Button>
      </CardContent>
    </Card>

    <!-- min-w-0 обязателен: без него широкий стол table раздувает grid-трек -->
    <div class="min-w-0 rounded-xl border bg-card shadow-sm">
      <Table class="min-w-[780px]">
        <TableHeader>
          <TableRow>
            <TableHead>Дата</TableHead>
            <TableHead>Тип</TableHead>
            <TableHead>Описание</TableHead>
            <TableHead>Категория</TableHead>
            <TableHead>Счёт</TableHead>
            <TableHead class="text-right">
              Сумма
            </TableHead>
            <TableHead class="text-center">
              Вложение
            </TableHead>
            <TableHead class="w-0" />
          </TableRow>
        </TableHeader>
        <TableBody>
          <template v-if="loading">
            <TableRow v-for="i in 5" :key="i">
              <TableCell colspan="8">
                <Skeleton class="h-5 w-full" />
              </TableCell>
            </TableRow>
          </template>
          <template v-else-if="items.length === 0">
            <TableRow>
              <TableCell colspan="8" class="py-10">
                <Empty>
                  <EmptyHeader>
                    <EmptyMedia variant="icon">
                      <InboxIcon />
                    </EmptyMedia>
                    <EmptyTitle>Операций не найдено</EmptyTitle>
                    <EmptyDescription>
                      Измените фильтры или добавьте первую операцию
                    </EmptyDescription>
                  </EmptyHeader>
                </Empty>
              </TableCell>
            </TableRow>
          </template>
          <TableRow v-for="item in items" v-else :key="item.id">
            <TableCell class="whitespace-nowrap">{{ formatDate(item.date) }}</TableCell>
            <TableCell>
              <Badge :variant="item.type === 'income' ? 'default' : 'secondary'">
                {{ TYPE_LABELS[item.type] }}
              </Badge>
            </TableCell>
            <TableCell class="max-w-52 truncate">
              {{ item.description || '—' }}
            </TableCell>
            <TableCell>{{ categoryName.get(item.category_id) ?? '—' }}</TableCell>
            <TableCell>{{ accountName.get(item.account_id) ?? '—' }}</TableCell>
            <TableCell class="text-right font-medium whitespace-nowrap tabular-nums" :class="amountClass(item.type)">
              {{ item.type === 'expense' ? '−' : '+' }}{{ formatMoney(item.amount) }}
            </TableCell>
            <TableCell class="text-center">
              <!-- Есть фото: кнопка открывает просмотрщик всех вложений -->
              <Button
                v-if="item.attachments.length"
                variant="ghost"
                size="icon-sm"
                :title="`Просмотр фото (${item.attachments.length})`"
                @click="openGallery(item)"
              >
                <PaperclipIcon data-icon />
                <span class="sr-only">Показать фото</span>
              </Button>
              <span v-else class="text-muted-foreground">—</span>
            </TableCell>
            <TableCell class="w-0">
              <div class="flex justify-end gap-1">
                <Button variant="ghost" size="icon-sm" @click="openEdit(item)">
                  <PencilIcon data-icon />
                  <span class="sr-only">Изменить</span>
                </Button>
                <Button variant="ghost" size="icon-sm" @click="deleteTarget = item">
                  <Trash2Icon data-icon />
                  <span class="sr-only">Удалить</span>
                </Button>
              </div>
            </TableCell>
          </TableRow>
        </TableBody>
      </Table>
    </div>

    <div v-if="!loading && total > 0" class="flex flex-wrap items-center justify-between gap-2 text-sm">
      <span class="text-muted-foreground">
        {{ rangeStart }}–{{ rangeEnd }} из {{ total }}
      </span>
      <div class="flex items-center gap-2">
        <Button variant="outline" size="sm" :disabled="page <= 1" @click="page -= 1">
          Назад
        </Button>
        <span class="text-muted-foreground tabular-nums">
          {{ page }} / {{ totalPages }}
        </span>
        <Button variant="outline" size="sm" :disabled="page >= totalPages" @click="page += 1">
          Вперёд
        </Button>
      </div>
    </div>

    <Dialog v-model:open="dialogOpen">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>
            {{ editing ? 'Изменить операцию' : 'Новая операция' }}
          </DialogTitle>
          <DialogDescription>
            Укажите тип, сумму и категорию операции
          </DialogDescription>
        </DialogHeader>
        <form class="flex flex-col gap-4" @submit.prevent="submit">
          <FieldGroup>
            <Field>
              <FieldLabel>Тип</FieldLabel>
              <ToggleGroup :model-value="form.type" type="single" @update:model-value="onFormType">
                <ToggleGroupItem value="income">
                  Доход
                </ToggleGroupItem>
                <ToggleGroupItem value="expense">
                  Расход
                </ToggleGroupItem>
              </ToggleGroup>
            </Field>
            <Field data-orientation="vertical" :data-invalid="errors.amount ? 'true' : undefined">
              <FieldLabel for="tx-amount">
                Сумма, ₽
              </FieldLabel>
              <Input
                id="tx-amount"
                type="text"
                inputmode="decimal"
                placeholder="0,00"
                :model-value="form.amount"
                :aria-invalid="errors.amount ? 'true' : undefined"
                @update:model-value="form.amount = String($event)"
              />
              <FieldError v-if="errors.amount" :errors="[errors.amount]" />
            </Field>
            <Field data-orientation="vertical" :data-invalid="errors.date ? 'true' : undefined">
              <FieldLabel for="tx-date">
                Дата
              </FieldLabel>
              <Input
                id="tx-date"
                type="date"
                :model-value="form.date"
                :aria-invalid="errors.date ? 'true' : undefined"
                @update:model-value="form.date = String($event)"
              />
              <FieldError v-if="errors.date" :errors="[errors.date]" />
            </Field>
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
            <Field>
              <FieldLabel for="tx-description">
                Описание
              </FieldLabel>
              <Input
                id="tx-description"
                type="text"
                placeholder="Например, продукты в магазине"
                :model-value="form.description"
                @update:model-value="form.description = String($event)"
              />
            </Field>
            <!-- Фото: у новой операции сначала выбираются (локальное превью),
                 а грузятся на сервер после сохранения; у существующей — сразу -->
            <Field>
              <FieldLabel>Фото</FieldLabel>
              <input
                ref="photoInput"
                type="file"
                multiple
                accept="image/jpeg,image/png,image/webp"
                class="hidden"
                @change="onPhotoChange"
              />
              <div class="flex flex-wrap items-center gap-3">
                <div
                  v-for="a in editing?.attachments ?? []"
                  :key="a.id"
                  class="group relative h-20 w-28 shrink-0 overflow-hidden rounded-md border bg-muted"
                  :title="a.filename"
                >
                  <img
                    :src="transactionsApi.attachmentUrl(a.id)"
                    :alt="a.filename"
                    class="h-full w-full object-cover"
                  />
                  <Button
                    variant="secondary"
                    size="icon"
                    type="button"
                    class="absolute right-1 top-1 h-6 w-6 opacity-0 transition-opacity group-hover:opacity-100"
                    title="Удалить фото"
                    @click="removePhoto(a.id)"
                  >
                    <XIcon />
                  </Button>
                </div>
                <div
                  v-for="(p, i) in pendingPhotos"
                  :key="p.url"
                  class="group relative h-20 w-28 shrink-0 overflow-hidden rounded-md border bg-muted"
                  :title="p.file.name"
                >
                  <img :src="p.url" :alt="p.file.name" class="h-full w-full object-cover" />
                  <Button
                    variant="secondary"
                    size="icon"
                    type="button"
                    class="absolute right-1 top-1 h-6 w-6 opacity-0 transition-opacity group-hover:opacity-100"
                    title="Убрать из списка"
                    @click="removePendingPhoto(i)"
                  >
                    <XIcon />
                  </Button>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  type="button"
                  :disabled="uploadingPhoto"
                  @click="pickPhoto"
                >
                  <CameraIcon data-icon />
                  {{ uploadingPhoto ? 'Загрузка…' : 'Добавить фото' }}
                </Button>
              </div>
              <p v-if="!editing" class="text-xs text-muted-foreground">
                Фото будут загружены после сохранения операции
              </p>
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

    <AttachmentsDialog v-model:open="galleryOpen" :transaction="galleryTarget" />

    <AlertDialog :open="deleteTarget !== null" @update:open="onDialogOpen">
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>
            Удалить операцию?
          </AlertDialogTitle>
          <AlertDialogDescription>
            <template v-if="deleteTarget">
              Операция от {{ formatDate(deleteTarget.date) }} на сумму
              {{ formatMoney(deleteTarget.amount) }} будет удалена безвозвратно.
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