<script setup>
import { ref, watch, computed } from 'vue'
import { getColumn } from '../api'

const props = defineProps({ dataset: { type: Object, required: true } })

const selected = ref(props.dataset.columns[0].name)
const detail = ref(null)
const error = ref('')

const max = computed(() => Math.max(1, ...(detail.value?.bins ?? []).map((b) => b.count)))
const statLabels = [
  ['count', 'Count'], ['mean', 'Mean'], ['std', 'Std dev'], ['min', 'Min'],
  ['25%', '25%'], ['50%', 'Median'], ['75%', '75%'], ['max', 'Max'],
]
const fmt = (v) =>
  v === null ? '—' : Number(v).toLocaleString(undefined, { maximumFractionDigits: 3 })

watch(
  selected,
  async (name) => {
    detail.value = null
    error.value = ''
    try {
      detail.value = await getColumn(props.dataset.id, name)
    } catch (e) {
      error.value = e.message
    }
  },
  { immediate: true }
)
</script>

<template>
  <section class="columns">
    <ul class="column-list">
      <li v-for="c in dataset.columns" :key="c.name">
        <button :aria-current="selected === c.name" @click="selected = c.name">
          <span>{{ c.name }}</span>
          <small>{{ c.kind }}<template v-if="c.missing"> · {{ c.missing }} missing</template></small>
        </button>
      </li>
    </ul>

    <div class="detail">
      <p v-if="error" class="notice error" role="alert">{{ error }}</p>
      <p v-else-if="!detail">Loading…</p>
      <template v-else>
        <h2>{{ detail.name }}</h2>
        <dl v-if="detail.stats" class="statgrid">
          <div v-for="[key, label] in statLabels" :key="key">
            <dt>{{ label }}</dt>
            <dd>{{ fmt(detail.stats[key]) }}</dd>
          </div>
        </dl>
        <h3>{{ detail.kind === 'numeric' ? 'Distribution' : 'Most common values' }}</h3>
        <ul class="bars">
          <li v-for="b in detail.bins" :key="b.label">
            <span class="label">{{ b.label }}</span>
            <span class="track"><span class="fill" :style="{ width: (b.count / max) * 100 + '%' }"></span></span>
            <span class="count">{{ b.count }}</span>
          </li>
        </ul>
      </template>
    </div>
  </section>
</template>
