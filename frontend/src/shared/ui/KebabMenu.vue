<script setup lang="ts" generic="Key extends string">
import { nextTick, ref, useId, useTemplateRef } from 'vue'
import type { RouteLocationRaw } from 'vue-router'

import BaseIcon from './BaseIcon.vue'
import IconButton from './IconButton.vue'
import type { IconName } from './icons'

/** The actions for one thing, behind a button with three dots. */
const { label, items } = defineProps<{
  /** Names the button and the menu: "Actions for Playbook". */
  label: string
  items: readonly {
    key: Key
    label: string
    icon: IconName
    /** Makes it a link. Other items emit `select`. */
    to?: RouteLocationRaw
    isDanger?: boolean
  }[]
}>()
const emit = defineEmits<{ select: [key: Key] }>()

const id = useId()
const isOpen = ref(false)
const root = useTemplateRef('root')
const menu = useTemplateRef('menu')

const entries = () => [...(menu.value?.querySelectorAll<HTMLElement>('[role="menuitem"]') ?? [])]

async function open(position: 0 | -1 = 0): Promise<void> {
  isOpen.value = true
  await nextTick()
  entries().at(position)?.focus()
}

function close(): void {
  isOpen.value = false
  root.value?.querySelector('button')?.focus()
}

function select(key: Key): void {
  // First, so that a dialog the action opens gives the focus back to the button.
  close()
  emit('select', key)
}

function move(event: KeyboardEvent): void {
  const all = entries()
  const current = all.findIndex((entry) => entry === document.activeElement)
  const targets: Partial<Record<string, number>> = {
    ArrowDown: (current + 1) % all.length,
    ArrowUp: current - 1,
    Home: 0,
    End: -1,
  }
  const target = targets[event.key]
  if (target === undefined) return
  event.preventDefault()
  all.at(target)?.focus()
}

/** A click elsewhere or the Tab key moves the focus out. */
function onFocusOut(event: FocusEvent): void {
  if (!(event.relatedTarget instanceof Node && root.value?.contains(event.relatedTarget))) {
    isOpen.value = false
  }
}
</script>

<template>
  <div ref="root" class="kebab" @focusout="onFocusOut">
    <IconButton
      icon="more"
      :label="label"
      aria-haspopup="menu"
      :aria-expanded="isOpen"
      :aria-controls="isOpen ? id : undefined"
      @click="isOpen ? close() : open()"
      @keydown.down.prevent="open()"
      @keydown.up.prevent="open(-1)"
    />
    <!-- Focusable, so that a click on its edge does not count as leaving it. -->
    <div
      v-if="isOpen"
      :id="id"
      ref="menu"
      role="menu"
      tabindex="-1"
      :aria-label="label"
      @keydown="move"
      @keydown.esc.stop="close"
    >
      <template v-for="item in items" :key="item.key">
        <RouterLink v-if="item.to" :to="item.to" role="menuitem" tabindex="-1">
          <BaseIcon :name="item.icon" />{{ item.label }}
        </RouterLink>
        <button
          v-else
          type="button"
          role="menuitem"
          tabindex="-1"
          :class="{ danger: item.isDanger }"
          @click="select(item.key)"
        >
          <BaseIcon :name="item.icon" />{{ item.label }}
        </button>
      </template>
    </div>
  </div>
</template>

<style scoped>
.kebab {
  position: relative;
  flex: none;
}

[role='menu'] {
  position: absolute;
  z-index: 1;
  top: 100%;
  right: 0;
  display: grid;
  min-width: 11rem;
  margin-top: var(--space-1);
  padding: var(--space-1);
  border: 1px solid var(--color-line);
  border-radius: var(--radius);
  background: var(--color-surface);
  box-shadow: var(--shadow);
}

[role='menu']:focus {
  outline: none;
}

[role='menuitem'] {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 2.75rem;
  padding: var(--space-2) var(--space-3);
  border: 0;
  border-radius: calc(var(--radius) - 2px);
  background: none;
  color: var(--color-ink);
  text-align: start;
  text-decoration: none;
  cursor: pointer;
}

[role='menuitem']:is(:hover, :focus) {
  background: var(--color-hover);
}

.danger {
  color: var(--color-danger);
}

.danger:is(:hover, :focus) {
  background: var(--color-danger-surface);
}
</style>
