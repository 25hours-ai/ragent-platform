<template>
  <div class="app-layout">
    <Header />
    <main class="app-main">
      <slot />
    </main>
  </div>
</template>

<script>
import Header from './Header.vue'

export default {
  name: 'AppLayout',
  components: { Header }
}
</script>

<style scoped>
.app-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-main {
  flex: 1;
  display: flex;
  flex-direction: column;
}
</style>
