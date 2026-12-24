<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'
import { z } from 'zod'

import { useApi } from '@/api/client'
import { email } from '@/shared/forms/fields'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import FormField from '@/shared/ui/FormField.vue'

import AuthLayout from './AuthLayout.vue'
import { useSessionStore } from './session'

const api = useApi()
const session = useSessionStore()
const route = useRoute()
const router = useRouter()

const { values, errors, formError, isSubmitting, submit } = useForm({
  initial: () => ({ email: '', password: '' }),
  schema: z.object({ email, password: z.string().min(1, 'Enter your password.') }),
  submit: async (credentials) => {
    session.start(await api.login(credentials), credentials.email)
    await router.replace(returnPath())
  },
})

/** Only paths inside this app: the query string is under the control of whoever made the link. */
function returnPath(): string {
  const { redirect } = route.query
  return typeof redirect === 'string' && /^\/(?![/\\])/.test(redirect) ? redirect : '/'
}
</script>

<template>
  <AuthLayout heading="Sign in">
    <BaseAlert v-if="session.endReason === 'expired'" tone="warning">
      Your session has expired. Sign in again to continue.
    </BaseAlert>
    <BaseForm class="stack" :submit="submit" :error="formError">
      <FormField v-slot="{ control }" label="Email" :error="errors.email">
        <input
          v-bind="control"
          v-model="values.email"
          class="input"
          type="email"
          autocomplete="username"
        />
      </FormField>
      <FormField v-slot="{ control }" label="Password" :error="errors.password">
        <input
          v-bind="control"
          v-model="values.password"
          class="input"
          type="password"
          autocomplete="current-password"
        />
      </FormField>
      <BaseButton type="submit" :busy="isSubmitting">
        {{ isSubmitting ? 'Signing in…' : 'Sign in' }}
      </BaseButton>
    </BaseForm>
    <p class="help">
      New here, or forgot your password? Ask an administrator for an invitation link.
    </p>
  </AuthLayout>
</template>

<style scoped>
.help {
  color: var(--color-ink-soft);
  font-size: var(--text-small);
}
</style>
