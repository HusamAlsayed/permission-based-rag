<script setup lang="ts" generic="Value extends string | number">
import BaseIcon from './BaseIcon.vue'

/**
 * A dropdown; the slot holds its <option> elements. The browser still provides the list, so it
 * works with the keyboard, screen readers and the pickers of phones.
 */
defineOptions({ inheritAttrs: false })
const value = defineModel<Value>({ required: true })
</script>

<template>
  <div class="select">
    <select v-bind="$attrs" v-model="value" class="input">
      <slot />
    </select>
    <BaseIcon name="chevron" />
  </div>
</template>

<style scoped>
.select {
  position: relative;
}

select {
  padding-right: 2.75rem;
  text-overflow: ellipsis;
  appearance: none;
  cursor: pointer;
}

/* Browsers draw their own arrow at the very edge, each in a different place. */
svg {
  position: absolute;
  top: 50%;
  right: var(--space-3);
  width: 1.25rem;
  height: 1.25rem;
  color: var(--color-ink-soft);
  pointer-events: none;
  translate: 0 -50%;
}

select option {
  background: var(--color-surface);
  color: var(--color-ink);
}
</style>
