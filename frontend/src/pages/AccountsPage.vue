<script setup lang="ts">
import { toast } from 'vue-sonner'
import { PencilIcon, PlusIcon, Trash2Icon, WalletIcon } from '@lucide/vue'
import { onMounted, reactive, ref } from 'vue'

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

import { accountsApi, errorMessage } from '@/lib/api'
import type { Account, AccountType } from '@/lib/api'
import { ACCOUNT_TYPE_LABELS } from '@/lib/labels'
import { formatDate } from '@/lib/format'

const accounts = ref<Account[]>([])
const loading = ref(true)

async function load(): Promise<void> {
  loading.value = true
  try {
    accounts.value = await accountsApi.list()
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

const dialogOpen = ref(false)
const editing = ref<Account | null>(null)
const submitting = ref(false)
const form = reactive({ name: '', type: 'cash' as AccountType })
const errors = reactive({ name: '' })

function openCreate(): void {
  editing.value = null
  form.name = ''
  form.type = 'cash'
  errors.name = ''
  dialogOpen.value = true
}

function openEdit(account: Account): void {
  editing.value = account
  form.name = account.name
  form.type = account.type
  errors.name = ''
  dialogOpen.value = true
}

function validate(): boolean {
  errors.name = form.name.trim() ? '' : 'Укажите название счёта'
  return !errors.name
}

async function submit(): Promise<void> {
  if (!validate()) return
  submitting.value = true
  try {
    if (editing.value) {
      await accountsApi.update(editing.value.id, { name: form.name.trim(), type: form.type })
      toast.success('Счёт обновлён')
    }
    else {
      await accountsApi.create({ name: form.name.trim(), type: form.type })
      toast.success('Счёт добавлен')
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

const deleteTarget = ref<Account | null>(null)
const deleting = ref(false)

function onDialogOpen(open: boolean): void {
  if (!open) deleteTarget.value = null
}

async function confirmDelete(): Promise<void> {
  const target = deleteTarget.value
  if (!target) return
  deleting.value = true
  try {
    await accountsApi.remove(target.id)
    toast.success('Счёт удалён')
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
</script>

<template>
  <div class="grid gap-4">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-semibold tracking-tight">
          Счета
        </h1>
        <p class="text-muted-foreground text-sm">
          Кошельки, карты и банковские счета
        </p>
      </div>
      <Button @click="openCreate">
        <PlusIcon data-icon />
        Добавить
      </Button>
    </div>

    <div class="min-w-0 rounded-xl border bg-card shadow-sm">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Название</TableHead>
            <TableHead>Тип</TableHead>
            <TableHead>Создан</TableHead>
            <TableHead class="w-0" />
          </TableRow>
        </TableHeader>
        <TableBody>
          <template v-if="loading">
            <TableRow v-for="i in 3" :key="i">
              <TableCell colspan="4">
                <Skeleton class="h-5 w-full" />
              </TableCell>
            </TableRow>
          </template>
          <template v-else-if="accounts.length === 0">
            <TableRow>
              <TableCell colspan="4" class="py-10">
                <Empty>
                  <EmptyHeader>
                    <EmptyMedia variant="icon">
                      <WalletIcon />
                    </EmptyMedia>
                    <EmptyTitle>Счетов нет</EmptyTitle>
                    <EmptyDescription>
                      Добавьте первый счёт, чтобы учитывать операции
                    </EmptyDescription>
                  </EmptyHeader>
                </Empty>
              </TableCell>
            </TableRow>
          </template>
          <TableRow v-for="account in accounts" v-else :key="account.id">
            <TableCell class="font-medium">
              {{ account.name }}
            </TableCell>
            <TableCell>
              <Badge variant="secondary">
                {{ ACCOUNT_TYPE_LABELS[account.type] }}
              </Badge>
            </TableCell>
            <TableCell class="whitespace-nowrap">{{ formatDate(account.created_at.slice(0, 10)) }}</TableCell>
            <TableCell class="w-0">
              <div class="flex justify-end gap-1">
                <Button variant="ghost" size="icon-sm" @click="openEdit(account)">
                  <PencilIcon data-icon />
                  <span class="sr-only">Изменить</span>
                </Button>
                <Button variant="ghost" size="icon-sm" @click="deleteTarget = account">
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
      <DialogContent class="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle>
            {{ editing ? 'Изменить счёт' : 'Новый счёт' }}
          </DialogTitle>
          <DialogDescription>
            Название и тип счёта
          </DialogDescription>
        </DialogHeader>
        <form class="flex flex-col gap-4" @submit.prevent="submit">
          <FieldGroup>
            <Field data-orientation="vertical" :data-invalid="errors.name ? 'true' : undefined">
              <FieldLabel for="account-name">
                Название
              </FieldLabel>
              <Input
                id="account-name"
                type="text"
                placeholder="Например, Тинькофф"
                :model-value="form.name"
                :aria-invalid="errors.name ? 'true' : undefined"
                @update:model-value="form.name = String($event)"
              />
              <FieldError v-if="errors.name" :errors="[errors.name]" />
            </Field>
            <Field>
              <FieldLabel>Тип</FieldLabel>
              <Select v-model="form.type">
                <SelectTrigger class="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="cash">
                    Наличные
                  </SelectItem>
                  <SelectItem value="card">
                    Карта
                  </SelectItem>
                  <SelectItem value="bank">
                    Банковский счёт
                  </SelectItem>
                </SelectContent>
              </Select>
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

    <AlertDialog :open="deleteTarget !== null" @update:open="onDialogOpen">
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>
            Удалить счёт?
          </AlertDialogTitle>
          <AlertDialogDescription>
            <template v-if="deleteTarget">
              Счёт «{{ deleteTarget.name }}» будет удалён. Если на счёте есть операции,
              сервер запретит удаление.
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