<script setup>
import { useTheme } from '@/composables/useTheme'
import { useToast } from '@/composables/useToast'
import ToastContainer from '@/components/ToastContainer.vue'

// Initialize theme system on app mount
const { theme, variant, resolvedTheme } = useTheme()
const { toasts, dismissToast } = useToast()
</script>

<template>
  <div class="app-container">
    <router-view />
    <ToastContainer :toasts="toasts" @dismiss="dismissToast" />
  </div>
</template>

<style scoped>
.app-container {
  width: 100%;
  min-height: 100vh;
}
</style>
