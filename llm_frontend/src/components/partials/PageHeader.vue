<template>
  <div class="page-header">
    <h1>{{ title }}</h1>
    <p>{{ description }}</p>
  </div>
</template>

<script>
export default {
  name: 'PageHeader',
  props: {
    title: { type: String, required: true },
    description: { type: String, required: true }
  }
}
</script>

<style scoped>
.page-header { margin-bottom: var(--space-xl); }
.page-header h1 {
  font-family: var(--font-display);
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-primary);
  margin: 0 0 var(--space-xs) 0;
}
.page-header p {
  color: var(--text-secondary);
  margin: 0;
  font-size: 0.9rem;
}
</style>
