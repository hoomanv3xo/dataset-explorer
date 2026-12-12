<script setup>
import { ref, onMounted } from 'vue'
import { getCorrelation } from '../api'

const props = defineProps({ dataset: { type: Object, required: true } })
const data = ref(null)
const error = ref('')

onMounted(async () => {
  try {
    data.value = await getCorrelation(props.dataset.id)
  } catch (e) {
    error.value = e.message
  }
})

function cellStyle(v) {
  if (v === null) return {}
  const a = Math.abs(v).toFixed(2)
  return {
    background: v >= 0 ? `rgb(15 118 110 / ${a})` : `rgb(194 65 12 / ${a})`,
    color: Math.abs(v) > 0.55 ? '#fff' : 'inherit',
  }
}
</script>

<template>
  <section>
    <p v-if="error" class="notice error" role="alert">{{ error }}</p>
    <p v-else-if="!data">Loading…</p>
    <p v-else-if="data.columns.length < 2" class="notice">
      Correlations need at least two numeric columns.
    </p>
    <template v-else>
      <p class="hint">Teal is a positive correlation, orange is negative. Darker means stronger.</p>
      <div class="scroll">
        <div
          class="matrix"
          :style="{ gridTemplateColumns: `auto repeat(${data.columns.length}, minmax(3.4rem, 1fr))` }"
        >
          <span></span>
          <span v-for="c in data.columns" :key="'h' + c" class="head">{{ c }}</span>
          <template v-for="(row, i) in data.matrix" :key="data.columns[i]">
            <span class="head side">{{ data.columns[i] }}</span>
            <span
              v-for="(v, j) in row"
              :key="j"
              class="cell"
              :style="cellStyle(v)"
              :title="`${data.columns[i]} × ${data.columns[j]}`"
            >
              {{ v === null ? '—' : v.toFixed(2) }}
            </span>
          </template>
        </div>
      </div>
    </template>
  </section>
</template>
