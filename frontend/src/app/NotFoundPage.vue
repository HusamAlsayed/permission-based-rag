<script setup lang="ts"></script>

<template>
  <h1>Page not found</h1>
  <p class="lead">
    This address doesn't lead anywhere.
    <RouterLink :to="{ name: 'ask' }">Ask a question instead</RouterLink>.
  </p>
</template>
