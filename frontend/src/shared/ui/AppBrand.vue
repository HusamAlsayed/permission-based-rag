<script setup lang="ts"></script>

<template>
  <span class="brand">Best <mark>Practices</mark></span>
</template>

<style scoped>
.brand {
  font-family: var(--font-display);
  font-size: 1.375rem;
  font-weight: 750;
  letter-spacing: -0.03em;
  white-space: nowrap;
}

mark {
  padding: 0.05em 0.25em 0.1em;
  border-radius: 3px;
  background: var(--color-marker);
  color: var(--color-on-marker);
}
</style>
