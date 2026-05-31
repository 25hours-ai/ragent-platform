import { ref, computed, watch } from 'vue'

const theme = ref(localStorage.getItem('theme') || 'auto')
const variant = ref(localStorage.getItem('themeVariant') || 'quantum')

const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')

const resolvedTheme = computed(() => {
  if (theme.value === 'auto') {
    return mediaQuery.matches ? 'dark' : 'light'
  }
  return theme.value
})

function applyTheme() {
  const root = document.documentElement
  root.dataset.theme = resolvedTheme.value
  root.dataset.variant = variant.value
  localStorage.setItem('theme', theme.value)
  localStorage.setItem('themeVariant', variant.value)
}

function toggleTheme() {
  const order = ['auto', 'light', 'dark']
  const idx = order.indexOf(theme.value)
  theme.value = order[(idx + 1) % order.length]
}

function setTheme(t) {
  theme.value = t
}

function setVariant(v) {
  variant.value = v
}

watch([theme, variant], applyTheme)
mediaQuery.addEventListener('change', applyTheme)

// Apply immediately on import
applyTheme()

export function useTheme() {
  return { theme, variant, resolvedTheme, toggleTheme, setTheme, setVariant }
}
