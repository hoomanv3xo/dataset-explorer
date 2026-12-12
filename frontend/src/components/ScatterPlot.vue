<script setup>
import { ref, watch, computed } from 'vue'
import { getScatter } from '../api'

const props = defineProps({ dataset: { type: Object, required: true } })

const numeric = computed(() => props.dataset.columns.filter((c) => c.kind === 'numeric'))
const x = ref(numeric.value[0]?.name ?? '')
const y = ref(numeric.value[1]?.name ?? '')
const color = ref('')
const data = ref(null)
const error = ref('')

const W = 640
const H = 400
const M = { l: 60, r: 16, t: 16, b: 46 }
const PALETTE = ['#0f766e', '#c2410c', '#4f46e5', '#b45309', '#be185d', '#4d7c0f']
const fmt = (v) => Number(v.toPrecision(3)).toLocaleString()

watch(
  [x, y, color],
  async () => {
    if (!x.value || !y.value) return
    error.value = ''
    try {
      data.value = await getScatter(props.dataset.id, { x: x.value, y: y.value, color: color.value })
    } catch (e) {
      error.value = e.message
      data.value = null
    }
  },
  { immediate: true }
)

const plot = computed(() => {
  if (!data.value) return null
  const pts = data.value.points
  const span = (vals) => {
    let lo = Math.min(...vals)
    let hi = Math.max(...vals)
    if (lo === hi) { lo -= 1; hi += 1 }
    return [lo, hi]
  }
  const [x0, x1] = span(pts.map((p) => p.x))
  const [y0, y1] = span(pts.map((p) => p.y))
  const sx = (v) => M.l + ((v - x0) / (x1 - x0)) * (W - M.l - M.r)
  const sy = (v) => H - M.b - ((v - y0) / (y1 - y0)) * (H - M.t - M.b)
  const names = [...new Set(pts.map((p) => p.g).filter(Boolean))]
  const colorOf = (g) =>
    g === null ? PALETTE[0] : g === 'Other' ? '#94a3b8' : PALETTE[names.indexOf(g) % PALETTE.length]
  const ticks = (lo, hi) => Array.from({ length: 5 }, (_, i) => lo + ((hi - lo) * i) / 4)
  return {
    dots: pts.map((p) => ({ cx: sx(p.x), cy: sy(p.y), fill: colorOf(p.g) })),
    xt: ticks(x0, x1).map((v) => ({ v, pos: sx(v) })),
    yt: ticks(y0, y1).map((v) => ({ v, pos: sy(v) })),
    legend: names.map((n) => ({ n, fill: colorOf(n) })),
  }
})
</script>

<template>
  <section>
    <p v-if="numeric.length < 2" class="notice">A scatter plot needs at least two numeric columns.</p>
    <template v-else>
      <div class="controls">
        <label>X axis
          <select v-model="x"><option v-for="c in numeric" :key="c.name">{{ c.name }}</option></select>
        </label>
        <label>Y axis
          <select v-model="y"><option v-for="c in numeric" :key="c.name">{{ c.name }}</option></select>
        </label>
        <label>Color by
          <select v-model="color">
            <option value="">None</option>
            <option v-for="c in dataset.columns.filter((c) => c.name !== x && c.name !== y)" :key="c.name">{{ c.name }}</option>
          </select>
        </label>
      </div>

      <p v-if="error" class="notice error" role="alert">{{ error }}</p>
      <template v-else-if="plot">
        <p class="hint">
          Correlation r = {{ data.r ?? '—' }} · showing {{ data.shown.toLocaleString() }} of
          {{ data.total.toLocaleString() }} rows
        </p>
        <svg :viewBox="`0 0 ${W} ${H}`" class="chart" role="img" :aria-label="`Scatter plot of ${y} against ${x}`">
          <g class="axis">
            <g v-for="t in plot.xt" :key="'x' + t.v">
              <line :x1="t.pos" :x2="t.pos" :y1="M.t" :y2="H - M.b" />
              <text :x="t.pos" :y="H - M.b + 18" text-anchor="middle">{{ fmt(t.v) }}</text>
            </g>
            <g v-for="t in plot.yt" :key="'y' + t.v">
              <line :x1="M.l" :x2="W - M.r" :y1="t.pos" :y2="t.pos" />
              <text :x="M.l - 8" :y="t.pos + 4" text-anchor="end">{{ fmt(t.v) }}</text>
            </g>
            <text :x="(M.l + W - M.r) / 2" :y="H - 6" text-anchor="middle">{{ x }}</text>
            <text :x="14" :y="(M.t + H - M.b) / 2" text-anchor="middle" :transform="`rotate(-90 14 ${(M.t + H - M.b) / 2})`">{{ y }}</text>
          </g>
          <circle v-for="(d, i) in plot.dots" :key="i" :cx="d.cx" :cy="d.cy" r="3.5" :fill="d.fill" opacity="0.6" />
        </svg>
        <ul v-if="plot.legend.length" class="legend">
          <li v-for="l in plot.legend" :key="l.n"><i :style="{ background: l.fill }"></i>{{ l.n }}</li>
        </ul>
      </template>
    </template>
  </section>
</template>
