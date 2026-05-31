<template>
  <Teleport to="body">
    <Transition name="dialog">
      <div v-if="visible" class="dialog-overlay" @click="handleClose">
        <div class="dialog-container" @click.stop>
          <div class="dialog-header">
            <h3 class="dialog-title">{{ title }}</h3>
            <button class="dialog-close" @click="handleClose">&times;</button>
          </div>
          <div class="dialog-content">
            <slot></slot>
          </div>
          <div class="dialog-footer">
            <button v-if="showCancel" class="btn btn-secondary" @click="handleCancel">取消</button>
            <button v-if="showConfirm" class="btn btn-primary" @click="handleConfirm">{{ confirmText }}</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
export default {
  name: 'DocumentDialog',
  props: {
    visible: { type: Boolean, default: false },
    title: { type: String, required: true },
    showCancel: { type: Boolean, default: true },
    showConfirm: { type: Boolean, default: true },
    confirmText: { type: String, default: '确定' }
  },
  emits: ['close', 'cancel', 'confirm'],
  methods: {
    handleClose() { this.$emit('close') },
    handleCancel() { this.$emit('cancel') },
    handleConfirm() { this.$emit('confirm') }
  }
}
</script>

<style scoped>
.dialog-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: var(--z-modal);
  backdrop-filter: blur(4px);
}

.dialog-container {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  width: 90%;
  max-width: 560px;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  box-shadow: var(--shadow-lg);
}

.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 24px;
  border-bottom: 1px solid var(--border-subtle);
}

.dialog-title {
  font-size: 1.1rem;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.dialog-close {
  background: none;
  border: none;
  font-size: 1.4rem;
  cursor: pointer;
  color: var(--text-muted);
  padding: 0;
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  transition: all var(--transition-fast);
}
.dialog-close:hover { background: var(--bg-tertiary); color: var(--text-primary); }

.dialog-content {
  padding: 24px;
  flex: 1;
  overflow-y: auto;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 18px 24px;
  border-top: 1px solid var(--border-subtle);
}

/* Transition */
.dialog-enter-active { transition: opacity 0.2s ease; }
.dialog-leave-active { transition: opacity 0.15s ease; }
.dialog-enter-from, .dialog-leave-to { opacity: 0; }
.dialog-enter-active .dialog-container { animation: dialogIn 0.25s ease; }
.dialog-leave-active .dialog-container { animation: dialogOut 0.15s ease; }

@keyframes dialogIn { from { opacity: 0; transform: translateY(12px) scale(0.98); } to { opacity: 1; transform: translateY(0) scale(1); } }
@keyframes dialogOut { from { opacity: 1; transform: translateY(0); } to { opacity: 0; transform: translateY(8px); } }

@media (max-width: 768px) {
  .dialog-container { width: 95%; max-height: 90vh; }
  .dialog-header, .dialog-content, .dialog-footer { padding: 14px 18px; }
}
</style>
