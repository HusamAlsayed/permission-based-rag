<script setup lang="ts"></script>

<template>
  <!-- Three documents: one closed to you, one open, one with the passage that answers. -->
  <svg viewBox="0 0 460 330" aria-hidden="true">
    <g class="closed" transform="rotate(-9 120 180)">
      <rect class="sheet" x="26" y="62" width="180" height="236" rx="10" />
      <path class="bar" d="M50 96h84M50 130h132M50 154h132M50 178h110M50 202h132M50 226h92" />
    </g>
    <g class="open" transform="rotate(7 340 170)">
      <rect class="sheet" x="250" y="52" width="180" height="236" rx="10" />
      <path class="bar" d="M274 86h70M274 120h132M274 144h112M274 168h132M274 192h132M274 216h64" />
    </g>
    <g class="quoted">
      <rect class="sheet" x="126" y="26" width="208" height="278" rx="10" />
      <path class="title" d="M154 66h104" />
      <path class="bar" d="M154 104h152M154 128h130M154 228h152M154 252h96" />
      <path class="marker" d="M150 160h160M150 190h112" />
      <path class="bar strong" d="M158 160h144M158 190h96" />
    </g>
  </svg>
</template>

<style scoped>
path {
  fill: none;
  stroke-width: 7;
  stroke-linecap: round;
}

.closed .sheet {
  fill: var(--color-cover-raised);
}

.closed .bar {
  stroke: var(--color-cover);
  stroke-width: 12;
  stroke-linecap: butt;
}

.open .sheet {
  fill: #cdd6ff;
}

.open .bar {
  stroke: #a3b0ee;
}

.quoted .sheet {
  fill: #fff;
}

.quoted .bar {
  stroke: #d3daf3;
}

.quoted .title,
.quoted .strong {
  stroke: #121a3d;
}

.quoted .title {
  stroke-width: 11;
}

.marker {
  stroke: var(--color-marker);
  stroke-width: 23;
  stroke-linecap: butt;
  stroke-dasharray: 160;
  animation: draw 0.9s 0.3s ease-out backwards;
}

@keyframes draw {
  from {
    stroke-dashoffset: 160;
  }
}
</style>
