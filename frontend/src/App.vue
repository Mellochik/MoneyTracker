<script setup lang="ts">
import { type Component } from 'vue'
import {
  ArrowLeftRightIcon,
  LayoutDashboardIcon,
  RepeatIcon,
  SettingsIcon,
  TagsIcon,
  WalletIcon,
} from '@lucide/vue'
import { RouterLink, useRoute } from 'vue-router'

import LogoIcon from '@/components/LogoIcon.vue'
import { Toaster } from '@/components/ui/sonner'
import { cn } from '@/lib/utils'
import { theme } from './theme'

const route = useRoute()

const tabs: { to: string; label: string; icon: Component }[] = [
  { to: '/', label: 'Обзор', icon: LayoutDashboardIcon },
  { to: '/transactions', label: 'Операции', icon: ArrowLeftRightIcon },
  { to: '/accounts', label: 'Счета', icon: WalletIcon },
  { to: '/categories', label: 'Категории', icon: TagsIcon },
  { to: '/recurring', label: 'Регулярные', icon: RepeatIcon },
  { to: '/settings', label: 'Настройки', icon: SettingsIcon },
]
</script>

<template>
  <div class="bg-background min-h-svh">
    <header class="bg-background/95 sticky top-0 z-40 border-b backdrop-blur">
      <!-- Навигация одной строкой: название всегда полностью, шрифт обычный;
           при узком экране кнопки сворачиваются до компактных иконок -->
      <div class="mx-auto flex max-w-7xl items-center gap-1 px-2 py-2.5 sm:gap-3 sm:px-6 sm:py-3">
        <RouterLink to="/" class="flex shrink-0 items-center gap-1.5 text-lg font-semibold tracking-tight">
          <LogoIcon class="size-6 shrink-0" />
          <span>MoneyTracker</span>
        </RouterLink>
        <nav class="ml-auto min-w-0">
          <div class="flex items-center gap-0.5 lg:gap-1">
            <RouterLink
              v-for="t in tabs"
              :key="t.to"
              :to="t.to"
              :class="
                cn(
                  'inline-flex shrink-0 items-center gap-0.5 whitespace-nowrap rounded-md px-1.5 py-1.5 text-sm font-medium transition-colors lg:gap-1.5 lg:px-3',
                  route.path === t.to
                    ? 'bg-primary text-primary-foreground shadow'
                    : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                )
              "
              :title="t.label"
            >
              <component :is="t.icon" class="size-4 shrink-0" />
              <span class="hidden lg:inline">{{ t.label }}</span>
            </RouterLink>
          </div>
        </nav>
      </div>
    </header>

    <main class="mx-auto max-w-7xl px-3 py-4 sm:px-6 sm:py-6">
      <RouterView />
    </main>

    <Toaster position="top-right" :theme="theme.mode" :rich-colors="false" />
  </div>
</template>