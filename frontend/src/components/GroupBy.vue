<script setup>
import { ref, watch, computed } from 'vue'
import { getAggregate } from '../api'

const props = defineProps({ dataset: { type: Object, required: true } })

const cols = props.dataset.columns
const numeric = cols.filter((c) => c.kind === 'numeric')
const aggs = numeric.length ? ['mean', 'median', 'sum', 'min', 'max', 'count'] : ['count']
const group = ref((cols.find((c) => c.kind !== 'numeric') ?? cols[0]).name)
const metric = ref(numeric[0]?.name ?? '')
const agg = ref(numeric.length ? 'mean' : 'count')
const result = ref(null)
const error = ref('')

const max = computed(() => Math.max(1e-9, ...(result.value?.rows ?? []).map((r) => Math.abs(r.value ?? 0))))
const fmt = (v) => (v === null ? '—' : v.toLocaleString(undefined, { maximumFractionDigits: 2 }))

watch(
  [group, metric, agg],
  async () => {
    error.value = ''
    try {
      result.value = await getAggregate(props.dataset.id, {
        group: group.value,
        metric: agg.value === 'count' ? '' : metric.value,
        agg: agg.value,
      })
    } catch (e) {
      error.value = e.message
      result.value = null
    }
  },
  { immediate: true }
)
</script>

<template>
  <section>
    <div class="controls">
      <label>Group by
        <select v-model="group"><option v-for="c in cols" :key="c.name">{{ c.name }}</option></select>
      </label>
      <label>Calculate
        <select v-model="agg"><option v-for="a in aggs" :key="a">{{ a }}</option></select>
      </label>
      <label v-if="agg !== 'count'">Of column
        <select v-model="metric"><option v-for="c in numeric" :key="c.name">{{ c.name }}</option></select>
      </label>
    </div>

    <p v-if="error" class="notice error" role="alert">{{ error }}</p>
    <div v-else-if="result" class="detail">
      <h3 style="margin-top: 0">
        {{ agg === 'count' ? 'Row count' : `${agg} of ${metric}` }} by {{ group }}
      </h3>
      <ul class="bars wide">
        <li v-for="r in result.rows" :key="r.label">
          <span class="label">{{ r.label }}</span>
          <span class="track"><span class="fill" :style="{ width: (Math.abs(r.value ?? 0) / max) * 100 + '%' }"></span></span>
          <span class="count">{{ fmt(r.value) }}</span>
        </li>
      </ul>
      <p v-if="result.truncated" class="hint">Showing the top 20 groups.</p>
    </div>
  </section>
</template>
