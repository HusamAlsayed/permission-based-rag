<script setup lang="ts">
import { useOwnAvatar } from './own-profile'

const { size = '2.5rem' } = defineProps<{ size?: string }>()

const { photo, initials } = useOwnAvatar()
</script>

<template>
  <!-- Decorative: it always sits next to text that says whose it is. -->
  <span class="avatar" aria-hidden="true" :style="{ '--size': size }">
    <img v-if="photo" :src="photo" alt="" />
    <template v-else>{{ initials }}</template>
  </span>
</template>

<style scoped>
.avatar {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: var(--size);
  height: var(--size);
  overflow: hidden;
  border-radius: 50%;
  background: var(--color-marker);
  color: var(--color-on-marker);
  font-size: calc(var(--size) * 0.4);
  font-weight: 700;
  line-height: 1;
}

img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>
