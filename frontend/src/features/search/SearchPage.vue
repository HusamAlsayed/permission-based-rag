<script setup lang="ts">
import { useQuery } from '@tanstack/vue-query'
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { z } from 'zod'

import { useApi } from '@/api/client'
import { describeError } from '@/api/errors'
import { useSessionStore } from '@/features/auth/session'
import { optionalLabel, queryText } from '@/shared/forms/fields'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import BaseSelect from '@/shared/ui/BaseSelect.vue'
import FormField from '@/shared/ui/FormField.vue'

import { searchKey } from './search-cache'
import { parseSearch, RESULT_LIMITS, searchToQuery } from './search-query'
import SearchResultItem from './SearchResultItem.vue'

const api = useApi()
const session = useSessionStore()
const route = useRoute()
const router = useRouter()

const params = computed(() => parseSearch(route.query))
const hasQuery = computed(() => params.value.query !== '')
const canEdit = computed(() => session.can('documents.write'))

const { data, error, isFetching, refetch } = useQuery({
  queryKey: computed(() => searchKey(params.value)),
  queryFn: async ({ queryKey: [, { query, category, limit }], signal }) => {
    const { results } = await api.search({ query, category: category || null, limit }, signal)
    return results
  },
  enabled: hasQuery,
})

const { values, errors, formError, submit } = useForm({
  initial: () => ({ ...params.value }),
  schema: z.object({
    query: queryText('Enter what you are looking for.'),
    category: optionalLabel,
    limit: z.number(),
  }),
  submit: async (search) => {
    await router.push({
      query: searchToQuery({ ...search, category: search.category ?? '' }),
    })
  },
})

// Back and forward change the URL without the form.
watch(params, (current) => Object.assign(values, current))
</script>

<template>
  <h1>Search passages</h1>
  <p class="lead">Find the exact text in the documents your roles can see.</p>

  <BaseForm class="search card page-body" :submit="submit" :error="formError">
    <FormField v-slot="{ control }" class="query" label="Search for" :error="errors.query">
      <input v-bind="control" v-model="values.query" class="input" type="search" />
    </FormField>
    <FormField v-slot="{ control }" label="Category (optional)" :error="errors.category">
      <input v-bind="control" v-model="values.category" class="input" autocapitalize="none" />
    </FormField>
    <FormField v-slot="{ control }" label="Results" :error="errors.limit">
      <BaseSelect v-bind="control" v-model="values.limit">
        <option v-for="limit in RESULT_LIMITS" :key="limit" :value="limit">{{ limit }}</option>
      </BaseSelect>
    </FormField>
    <BaseButton type="submit">Search</BaseButton>
  </BaseForm>

  <section v-if="hasQuery" class="results" aria-label="Results" :aria-busy="isFetching">
    <BaseAlert v-if="error && !isFetching" tone="error">
      <p>{{ describeError(error) }}</p>
      <p><BaseButton variant="secondary" @click="refetch()">Try again</BaseButton></p>
    </BaseAlert>
    <template v-else>
      <p role="status" class="summary">
        <template v-if="data === undefined">Searching…</template>
        <template v-else-if="data.length === 0">
          Nothing found in the documents available to you. Try other words{{
            params.category ? ', or search without the category' : ''
          }}.
        </template>
        <template v-else>
          {{ data.length }} {{ data.length === 1 ? 'passage' : 'passages' }}, best match first
        </template>
      </p>
      <SearchResultItem
        v-for="result in data"
        :key="`${result.doc_id}/${result.chunk_index}`"
        :result="result"
        :can-edit="canEdit"
      />
    </template>
  </section>
</template>

<style scoped>
.search {
  display: grid;
  gap: var(--space-4);
}

.results {
  display: grid;
  gap: var(--space-4);
  margin-top: var(--space-6);
}

.summary {
  color: var(--color-ink-soft);
}

@media (width >= 48rem) {
  .search {
    grid-template-columns: minmax(0, 1fr) 13rem 6rem auto;
    align-items: start;
  }

  /* Lines the button up with the inputs, below the height of a label. */
  .search > button {
    margin-top: calc(1.55rem + var(--space-1));
  }

  .search > [role='alert'] {
    grid-column: 1 / -1;
  }
}
</style>
