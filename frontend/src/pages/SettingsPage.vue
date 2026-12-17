<script setup lang="ts">
import { toast } from 'vue-sonner'
import { DownloadIcon, FileSpreadsheetIcon, MonitorIcon, MoonIcon, SunIcon } from '@lucide/vue'
import { computed, ref, type Component } from 'vue'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { errorMessage, transactionsApi } from '@/lib/api'
import { todayIso } from '@/lib/format'
import { setThemeMode, theme, type ThemeMode } from '../theme'

const themeOptions: { value: ThemeMode; label: string; icon: Component }[] = [
  { value: 'system', label: 'Системная', icon: MonitorIcon },
  { value: 'light', label: 'Светлая', icon: SunIcon },
  { value: 'dark', label: 'Тёмная', icon: MoonIcon },
]

const themeMode = computed<string>({
  get: () => theme.mode,
  set: (v) => setThemeMode(v as ThemeMode),
})

// --- Экспорт ---

const exporting = ref<'csv' | 'xlsx' | null>(null)

async function exportData(format: 'csv' | 'xlsx'): Promise<void> {
  exporting.value = format
  try {
    const blob = await transactionsApi.exportData({}, format)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `transactions-${todayIso()}.${format}`
    link.click()
    URL.revokeObjectURL(url)
    toast.success(format === 'xlsx' ? 'Excel выгружен' : 'CSV выгружен')
  }
  catch (error) {
    toast.error(errorMessage(error))
  }
  finally {
    exporting.value = null
  }
}
</script>

<template>
  <div class="grid gap-4">
    <div>
      <h1 class="text-xl font-semibold tracking-tight">
        Настройки
      </h1>
      <p class="text-muted-foreground text-sm">
        Оформление, экспорт данных и информация о приложении
      </p>
    </div>

    <Card size="sm">
      <CardHeader>
        <CardTitle>Оформление</CardTitle>
        <CardDescription>
          Тема интерфейса. «Системная» автоматически следует настройкам вашей ОС.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ToggleGroup v-model="themeMode" type="single">
          <ToggleGroupItem v-for="opt in themeOptions" :key="opt.value" :value="opt.value">
            <component :is="opt.icon" />
            {{ opt.label }}
          </ToggleGroupItem>
        </ToggleGroup>
      </CardContent>
    </Card>

    <Card size="sm">
      <CardHeader>
        <CardTitle>Экспорт</CardTitle>
        <CardDescription>
          Выгрузка всех операций из базы в файл. CSV открывается в Excel и Google
          Таблицах, XLSX — нативный формат Excel.
        </CardDescription>
      </CardHeader>
      <CardContent class="flex flex-wrap gap-2">
        <Button variant="outline" :disabled="exporting !== null" @click="exportData('xlsx')">
          <FileSpreadsheetIcon data-icon />
          {{ exporting === 'xlsx' ? 'Выгрузка…' : 'Выгрузить Excel' }}
        </Button>
        <Button variant="outline" :disabled="exporting !== null" @click="exportData('csv')">
          <DownloadIcon data-icon />
          {{ exporting === 'csv' ? 'Выгрузка…' : 'Выгрузить CSV' }}
        </Button>
      </CardContent>
    </Card>

    <Card size="sm">
      <CardHeader>
        <CardTitle>О приложении</CardTitle>
      </CardHeader>
      <CardContent>
        <p class="text-muted-foreground text-sm">
          MoneyTracker — трекер доходов и расходов. Стек: FastAPI + SQLAlchemy +
          SQLite (backend), Vue 3 + Vite + Tailwind CSS + shadcn-vue + Unovis
          (frontend). Данные хранятся в файле
          <code class="rounded bg-muted px-1 py-0.5">backend/money.db</code>.
        </p>
      </CardContent>
    </Card>
  </div>
</template>