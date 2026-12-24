<script setup lang="ts">
import AppBrand from '@/shared/ui/AppBrand.vue'

import CoverArt from './CoverArt.vue'

const { heading } = defineProps<{ heading: string }>()
</script>

<template>
  <div class="split">
    <div class="cover">
      <AppBrand />
      <CoverArt class="art" />
      <p>Answers from your own documents, with the passage to prove it.</p>
    </div>
    <main>
      <h1>{{ heading }}</h1>
      <slot />
    </main>
  </div>
</template>

<style scoped>
.split {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  min-height: 100vh;
}

.cover {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--space-5);
  padding: clamp(1.5rem, 4vw, 3.5rem);
  background: var(--color-cover);
  color: var(--color-on-cover);
}

.cover p {
  max-width: 16em;
  font: 650 clamp(1.5rem, 2.6vw, 2.25rem) / 1.15 var(--font-display);
  letter-spacing: -0.02em;
  text-wrap: balance;
}

.art {
  width: min(100%, 30rem);
  max-height: 50vh;
}

main {
  display: grid;
  align-content: center;
  gap: var(--space-5);
  width: min(100%, 29rem);
  margin-inline: auto;
  padding: var(--space-6) var(--page-gutter);
}

@media (width < 60rem) {
  .split {
    grid-template: auto 1fr / minmax(0, 1fr);
  }

  .cover {
    padding: var(--space-4) var(--page-gutter);
  }

  .cover p,
  .art {
    display: none;
  }

  main {
    align-content: start;
    padding-top: var(--space-7);
  }
}
</style>
