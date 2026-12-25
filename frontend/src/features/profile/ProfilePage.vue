<script setup lang="ts">
import { useQuery, useQueryClient } from '@tanstack/vue-query'

import { useApi } from '@/api/client'
import { describeError } from '@/api/errors'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'

import ProfileForm from './ProfileForm.vue'

const PROFILE_KEY = ['profile']

const api = useApi()

// Never start editing from a cached copy: saving it would undo changes made since.
useQueryClient().removeQueries({ queryKey: PROFILE_KEY })
const { data, error, isFetching, refetch } = useQuery({
  queryKey: PROFILE_KEY,
  queryFn: ({ signal }) => api.getProfile(signal),
  gcTime: 0,
  refetchOnReconnect: false,
})
</script>

<template>
  <h1>Your profile</h1>
  <p class="lead">Change your name or your password.</p>

  <div class="page-body stack">
    <ProfileForm v-if="data" :profile="data" />
    <BaseAlert v-else-if="error && !isFetching" tone="error">
      <p>{{ describeError(error) }}</p>
      <p><BaseButton variant="secondary" @click="refetch()">Try again</BaseButton></p>
    </BaseAlert>
    <p v-else role="status">Loading…</p>
  </div>
</template>
