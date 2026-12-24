<script setup lang="ts">
import { keepPreviousData, useInfiniteQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { z } from 'zod'

import { useApi, type DocumentSummary } from '@/api/client'
import { describeError } from '@/api/errors'
import { canChangeDocument } from '@/features/auth/permissions'
import RoleBadge from '@/features/auth/RoleBadge.vue'
import { useSessionStore } from '@/features/auth/session'
import { formatDate } from '@/shared/format-date'
import { tagList } from '@/shared/forms/fields'
import { useForm } from '@/shared/forms/use-form'
import BaseAlert from '@/shared/ui/BaseAlert.vue'
import BaseButton from '@/shared/ui/BaseButton.vue'
import BaseForm from '@/shared/ui/BaseForm.vue'
import type { TableColumn } from '@/shared/ui/data-table'
import DataTable from '@/shared/ui/DataTable.vue'
import FormField from '@/shared/ui/FormField.vue'
import IconButton from '@/shared/ui/IconButton.vue'

import DeleteDocument from './DeleteDocument.vue'
import { documentsKey, invalidateDocuments } from './documents-cache'
import { type DocumentFilters, filtersToQuery, hasFilters, parseFilters } from './documents-query'
import { useWriters } from './use-writers'

const api = useApi()
const session = useSessionStore()
const route = useRoute()
const router = useRouter()
const queryClient = useQueryClient()

const filters = computed(() => parseFilters(route.query))
const isFiltered = computed(() => hasFilters(filters.value))

const {
  data,
  error,
  isFetching,
  isFetchingNextPage,
  isFetchNextPageError,
  isPlaceholderData,
  hasNextPage,
  fetchNextPage,
  refetch,
} = useInfiniteQuery({
  queryKey: computed(() => documentsKey(filters.value)),
  queryFn: ({ queryKey: [, { search, writer, tags }], pageParam, signal }) =>
    api.listDocuments(
      {
        ...(search && { search }),
        ...(writer && { writer }),
        ...(tags.length > 0 && { tags }),
        ...(pageParam !== null && { page_token: pageParam }),
      },
      signal,
    ),
  initialPageParam: null as string | null,
  getNextPageParam: (lastPage) => lastPage.next_page_token,
  // Without it the table, and the keyboard focus in it, would vanish while a filter loads.
  placeholderData: keepPreviousData,
})
const documents = computed(() => data.value?.pages.flatMap((page) => page.documents))

const inputs = ({ search, writer, tags }: DocumentFilters) => ({
  search,
  writer,
  tags: tags.join(', '),
})
const { values, errors, formError, submit } = useForm({
  initial: () => inputs(filters.value),
  schema: z.object({
    search: z.string().trim().max(300, 'Use at most 300 characters.'),
    writer: z.string().trim().max(128, 'Use at most 128 characters.'),
    tags: tagList,
  }),
  submit: async (chosen) => {
    await router.push({ query: filtersToQuery(chosen) })
  },
})

const { names, writerName } = useWriters()
const writerOptions = computed(() => {
  const { writer } = filters.value
  const options = [...names.value]
  // A shared link may name someone who is not in the list, or not yet.
  if (writer !== '' && !names.value.has(writer)) options.push([writer, writerName(writer)])
  return options
})

// Links, back and forward change the URL without the form.
watch(filters, (current) => Object.assign(values, inputs(current)))

type ColumnKey = 'title' | 'category' | 'tags' | 'roles' | 'writer' | 'updated' | 'actions'
const columns = computed(() => {
  const all: TableColumn<DocumentSummary, ColumnKey>[] = [
    { key: 'title', label: 'Title', isRowHeader: true },
    { key: 'category', label: 'Category', text: (document) => document.category },
    { key: 'tags', label: 'Tags', text: (document) => document.tags.join(', ') },
    { key: 'roles', label: 'Shared with' },
    { key: 'writer', label: 'Writer' },
    { key: 'updated', label: 'Updated' },
  ]
  if (session.can('documents.write')) all.push({ key: 'actions', label: 'Actions' })
  return all
})

const byWriter = (writer: string) => ({ query: filtersToQuery({ ...filters.value, writer }) })

const status = useTemplateRef('status')

async function showMore(): Promise<void> {
  // It would cancel a running refresh and keep outdated rows, such as a deleted document.
  if (isFetching.value) return
  await fetchNextPage()
  await nextTick()
  // The clicked button may be gone, and the focus with it. Leave it alone if the user moved on.
  if (document.activeElement === document.body) status.value?.focus()
}

const deletedTitle = ref<string | null>(null)

function onDeleted(title: string): void {
  deletedTitle.value = title
  // The row, and the button that had the focus, are about to go.
  status.value?.focus()
  void invalidateDocuments(queryClient)
}

function retry(): void {
  void (isFetchNextPageError.value ? showMore() : refetch())
}
</script>

<template>
  <div class="heading">
    <div>
      <h1>Documents</h1>
      <p class="lead">Everything your roles can see.</p>
    </div>
    <IconButton
      v-if="session.can('documents.write')"
      icon="plus"
      label="Add document"
      variant="primary"
      :to="{ name: 'document-new' }"
    />
  </div>

  <BaseForm class="filters card page-body" :submit="submit" :error="formError">
    <FormField v-slot="{ control }" label="Title contains" :error="errors.search">
      <input v-bind="control" v-model="values.search" class="input" type="search" />
    </FormField>
    <FormField v-slot="{ control }" label="Tags" :error="errors.tags">
      <input
        v-bind="control"
        v-model="values.tags"
        class="input"
        placeholder="api, rollout"
        autocapitalize="none"
      />
    </FormField>
    <FormField v-slot="{ control }" label="Writer" :error="errors.writer">
      <select v-bind="control" v-model="values.writer" class="input">
        <option value="">Anyone</option>
        <option v-for="[id, name] in writerOptions" :key="id" :value="id">{{ name }}</option>
      </select>
    </FormField>
    <IconButton icon="filter" label="Filter" variant="primary" type="submit" />
  </BaseForm>

  <section class="results" aria-label="Results" :aria-busy="isFetching">
    <div v-if="documents || !error" class="actions">
      <p ref="status" role="status" class="summary" tabindex="-1">
        <template v-if="documents === undefined || isPlaceholderData">Loading…</template>
        <template v-else-if="documents.length > 0">
          {{ hasNextPage ? 'First ' : '' }}{{ documents.length }}
          {{ documents.length === 1 ? 'document' : 'documents' }}
        </template>
        <template v-else-if="isFiltered">No document matches these filters.</template>
        <template v-else>There are no documents for your roles yet.</template>
      </p>
      <RouterLink v-if="isFiltered" :to="{ name: 'documents' }" @click="status?.focus()">
        Clear filters
      </RouterLink>
    </div>

    <BaseAlert v-if="deletedTitle !== null" tone="success">
      “{{ deletedTitle }}” is deleted. Searches and answers no longer use it.
    </BaseAlert>

    <DataTable
      v-if="documents && documents.length > 0"
      label="Documents"
      :columns="columns"
      :rows="documents"
      :row-key="(document) => document.doc_id"
    >
      <template #title="{ row }">
        <RouterLink class="title" :to="{ name: 'document', params: { docId: row.doc_id } }">
          {{ row.title }}
        </RouterLink>
        <span class="doc-id">{{ row.doc_id }}</span>
      </template>
      <template #roles="{ row }">
        <span class="roles">
          <RoleBadge v-for="role in row.allowed_roles" :key="role" :role="role" />
        </span>
      </template>
      <template #writer="{ row }">
        <RouterLink
          v-if="row.writer !== null"
          :to="byWriter(row.writer)"
          :aria-label="`Only documents by ${writerName(row.writer)}`"
        >
          {{ writerName(row.writer) }}
        </RouterLink>
        <template v-else>Unknown</template>
      </template>
      <template #updated="{ row }">
        <time class="date" :datetime="row.updated_at">{{ formatDate(row.updated_at) }}</time>
      </template>
      <template #actions="{ row }">
        <span v-if="canChangeDocument(session.roles, row.allowed_roles)" class="buttons">
          <IconButton
            icon="edit"
            :label="`Edit ${row.title}`"
            :to="{ name: 'document-edit', params: { docId: row.doc_id } }"
          />
          <DeleteDocument :doc-id="row.doc_id" :title="row.title" @deleted="onDeleted(row.title)" />
        </span>
      </template>
    </DataTable>

    <BaseAlert v-if="error && !isFetching" tone="error">
      <p>{{ describeError(error) }}</p>
      <p><BaseButton variant="secondary" @click="retry">Try again</BaseButton></p>
    </BaseAlert>
    <div v-else-if="hasNextPage && !isPlaceholderData" class="actions">
      <BaseButton variant="secondary" :busy="isFetching" @click="showMore">
        {{ isFetchingNextPage ? 'Loading…' : 'Show more' }}
      </BaseButton>
    </div>
  </section>
</template>

<style scoped>
.heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
}

.filters {
  display: grid;
  gap: var(--space-4);
}

.results {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-4);
  margin-top: var(--space-6);
}

.summary {
  color: var(--color-ink-soft);
}

.summary:focus {
  outline: none;
}

.title {
  display: block;
  min-width: 12rem;
  overflow-wrap: anywhere;
}

.title + .doc-id {
  color: var(--color-ink-soft);
  font-weight: 400;
}

.roles {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
}

.date {
  white-space: nowrap;
}

/* As tall as the buttons, but without making the row taller. */
.buttons {
  display: flex;
  margin-block: calc(-1 * var(--space-2));
}

@media (width >= 48rem) {
  .filters {
    grid-template-columns: repeat(3, minmax(0, 1fr)) auto;
    align-items: start;
  }

  /* Lines the button up with the inputs, below the height of a label. */
  .filters > button {
    margin-top: calc(1.55rem + var(--space-1));
  }

  .filters > [role='alert'] {
    grid-column: 1 / -1;
  }
}
</style>
