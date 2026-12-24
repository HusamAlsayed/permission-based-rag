<script setup lang="ts">
import { computed, useTemplateRef, watch } from 'vue'
import { useRoute } from 'vue-router'

import type { Permission } from '@/features/auth/permissions'
import RoleBadge from '@/features/auth/RoleBadge.vue'
import { useSessionStore } from '@/features/auth/session'
import AppBrand from '@/shared/ui/AppBrand.vue'
import BaseIcon from '@/shared/ui/BaseIcon.vue'
import type { IconName } from '@/shared/ui/icons'

const session = useSessionStore()
const route = useRoute()
const main = useTemplateRef('main')

interface Link {
  name: string
  label: string
  icon: IconName
  permission: Permission
}
const links: readonly Link[] = [
  { name: 'ask', label: 'Ask', icon: 'ask', permission: 'documents.read' },
  { name: 'search', label: 'Search', icon: 'search', permission: 'documents.read' },
  { name: 'documents', label: 'Documents', icon: 'documents', permission: 'documents.read' },
  { name: 'invite', label: 'Invite', icon: 'invite', permission: 'users.invite' },
]
const visibleLinks = computed(() => links.filter((link) => session.can(link.permission)))

// Without a page load, screen readers and keyboards would stay on the clicked link.
watch(
  () => route.path,
  () => main.value?.focus({ preventScroll: true }),
  { flush: 'post' },
)
</script>

<template>
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="shell">
    <header>
      <RouterLink :to="{ name: 'ask' }" class="home"><AppBrand /></RouterLink>
      <nav aria-label="Main">
        <RouterLink
          v-for="link in visibleLinks"
          :key="link.name"
          :to="{ name: link.name }"
          :class="{ current: route.meta.menu === link.name }"
        >
          <BaseIcon :name="link.icon" />{{ link.label }}
        </RouterLink>
      </nav>
      <div class="account">
        <p class="email">{{ session.email }}</p>
        <p class="roles"><RoleBadge v-for="role in session.roles" :key="role" :role="role" /></p>
        <RouterLink :to="{ name: 'profile' }">Edit profile</RouterLink>
        <button type="button" @click="session.end('signed-out')">Sign out</button>
      </div>
    </header>
    <main id="main" ref="main" tabindex="-1">
      <RouterView v-slot="{ Component }">
        <!-- An answer can take minutes to write: keep it while the user checks a source. -->
        <KeepAlive include="AskPage">
          <component :is="Component" />
        </KeepAlive>
      </RouterView>
    </main>
  </div>
</template>

<style scoped>
.shell {
  display: grid;
  grid-template-columns: 16rem minmax(0, 1fr);
  min-height: 100vh;
}

header {
  position: sticky;
  top: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  height: 100vh;
  height: 100dvh;
  padding: var(--space-6) var(--space-4) var(--space-4);
  overflow-y: auto;
  background: var(--color-cover);
  color: var(--color-on-cover);
}

header :focus-visible {
  outline-color: var(--color-marker);
}

.home {
  padding-inline: var(--space-3);
  color: inherit;
  text-decoration: none;
}

nav {
  display: grid;
  gap: var(--space-1);
}

nav a {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 2.75rem;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius);
  color: var(--color-on-cover-soft);
  font-weight: 550;
  text-decoration: none;
  transition: background-color 0.15s;
}

nav a:hover,
nav a.current,
nav a[aria-current='page'] {
  background: var(--color-cover-raised);
  color: var(--color-on-cover);
}

nav a.current svg,
nav a[aria-current='page'] svg {
  color: var(--color-marker);
}

.account {
  display: grid;
  gap: var(--space-2);
  margin-top: auto;
  padding: var(--space-4) var(--space-3) 0;
  border-top: 1px solid var(--color-cover-raised);
  font-size: var(--text-small);
}

.email {
  overflow: hidden;
  text-overflow: ellipsis;
}

.roles {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
}

.account a,
.account button {
  display: flex;
  align-items: center;
  justify-self: start;
  min-height: 2.5rem;
  padding: 0;
  border: 0;
  background: none;
  color: var(--color-on-cover-soft);
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
}

.account a:hover,
.account a[aria-current='page'],
.account button:hover {
  color: var(--color-on-cover);
  text-decoration: underline;
}

main {
  width: min(100%, var(--page-width));
  padding: clamp(var(--space-6), 6vw, 4.5rem) clamp(1rem, 5vw, 4rem) var(--space-7);
}

main:focus {
  outline: none;
}

.skip-link {
  position: absolute;
  z-index: 1;
  padding: var(--space-3);
  background: var(--color-surface);
  transform: translateY(-110%);
}

.skip-link:focus {
  transform: none;
}

@media (width < 60rem) {
  .shell {
    grid-template: auto 1fr / minmax(0, 1fr);
  }

  header {
    position: static;
    flex-flow: row wrap;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
    height: auto;
    padding: var(--space-3) var(--space-4);
  }

  .home {
    padding-inline: 0;
  }

  nav {
    display: flex;
    order: 1;
    width: 100%;
    overflow-x: auto;
  }

  nav a {
    flex: 1 0 auto;
    justify-content: center;
    padding-inline: var(--space-2);
  }

  nav a svg {
    display: none;
  }

  .account {
    display: flex;
    gap: var(--space-4);
    margin: 0;
    padding: 0;
    border: 0;
  }

  .account p {
    display: none;
  }
}
</style>
