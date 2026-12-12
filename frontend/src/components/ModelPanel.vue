<script setup>
import { ref, watch, computed } from 'vue'
import { trainModel } from '../api'

const props = defineProps({ dataset: { type: Object, required: true } })

const target = ref(props.dataset.columns[props.dataset.columns.length - 1].name)
const result = ref(null)
const error = ref('')
const loading = ref(false)

const max = computed(() => Math.max(1e-9, ...(result.value?.importances ?? []).map((i) => i.value)))

watch(target, () => {
  result.value = null
  error.value = ''
})

async function train() {
  loading.value = true
  error.value = ''
  result.value = null
  try {
    result.value = await trainModel(props.dataset.id, target.value)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section>
    <p class="hint">
      Pick a column to predict. A random forest is trained on the other columns and tested on rows it has not seen.
      Treat it as a quick baseline, not a tuned model.
    </p>
    <div class="controls">
      <label>Target column
        <select v-model="target"><option v-for="c in dataset.columns" :key="c.name">{{ c.name }}</option></select>
      </label>
      <button class="btn primary" :disabled="loading" @click="train">
        {{ loading ? 'Training…' : 'Train model' }}
      </button>
    </div>

    <p v-if="error" class="notice error" role="alert">{{ error }}</p>
    <div v-if="result" class="detail" aria-live="polite">
      <h2>{{ result.task }} for {{ result.target }}</h2>
      <p class="hint">{{ result.rows.toLocaleString() }} rows · {{ result.features }} feature columns</p>
      <dl class="statgrid">
        <div v-for="m in result.metrics" :key="m.label"><dt>{{ m.label }}</dt><dd>{{ m.value }}</dd></div>
        <div><dt>{{ result.cv.label }}</dt><dd>{{ result.cv.mean }} ± {{ result.cv.std }}</dd></div>
      </dl>
      <p class="verdict">{{ result.verdict }}</p>
      <h3>What the model relied on most</h3>
      <ul class="bars wide">
        <li v-for="i in result.importances" :key="i.label">
          <span class="label">{{ i.label }}</span>
          <span class="track"><span class="fill" :style="{ width: (i.value / max) * 100 + '%' }"></span></span>
          <span class="count">{{ i.value }}</span>
        </li>
      </ul>
    </div>
  </section>
</template>
