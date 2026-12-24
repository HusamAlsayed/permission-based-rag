<script setup lang="ts">
import { useSessionStore } from '@/features/auth/session'

const session = useSessionStore()
</script>

<template>
  <h1>You don't have access to this page</h1>
  <p class="lead">
    Your roles ({{ session.roles.join(', ') || 'none' }}) don't include it. Ask an administrator if
    you need it.
  </p>
</template>
