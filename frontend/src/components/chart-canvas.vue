<script setup lang="ts">
import { Chart, registerables, type ChartConfiguration } from 'chart.js'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { chartTheme } from '@/lib/chart-theme'

Chart.register(...registerables)

/** Подписи осей, легенды, сетка и шрифт под текущую тему */
function applyChartTheme() {
  const t = chartTheme()
  Chart.defaults.color = t.tick
  Chart.defaults.borderColor = t.grid
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily || 'sans-serif'
  Chart.defaults.font.size = 11
}

const props = defineProps<{
  config: ChartConfiguration
  /** Класс контейнера; высота должна быть задана (напр. h-72) */
  class?: string
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

function render(): void {
  chart?.destroy()
  chart = null
  if (!canvasRef.value) return
  applyChartTheme()
  chart = new Chart(canvasRef.value, props.config)
}

onMounted(render)
watch(() => props.config, render, { deep: true })
onBeforeUnmount(() => chart?.destroy())
</script>

<template>
  <div :class="props.class" class="relative">
    <canvas ref="canvasRef" />
  </div>
</template>
