<script setup>
import { ref } from 'vue'
import { runQuery } from '../api'

const props = defineProps({ datasets: { type: Array, required: true } })
const emit = defineEmits(['created', 'explore'])

const sql = ref('')
const name = ref('query_result')
const loading = ref(false)
const error = ref('')
const done = ref(null)

function addTable(table) {
  sql.value += (sql.value && !/\s$/.test(sql.value) ? ' ' : '') + table
}

// Build a starter query: join the first two datasets on a column they share
function example() {
  const [a, b] = props.datasets
  if (!a) return
  const shared = b && a.columns.map((c) => c.name).find((n) => b.columns.some((c) => c.name === n))
  sql.value = shared
    ? `SELECT *\nFROM ${a.table}\nJOIN ${b.table} ON ${a.table}."${shared}" = ${b.table}."${shared}"\nLIMIT 100`
    : `SELECT *\nFROM ${a.table}\nLIMIT 100`
}

async function run() {
  if (!sql.value.trim()) return
  loading.value = true
  error.value = ''
  done.value = null
  try {
    const ds = await runQuery(sql.value, name.value)
    done.value = ds
    emit('created', ds)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section>
    <p class="hint">Each dataset is a table. Click a name to add it to the query, then run it. Results become a new dataset.</p>
    <ul class="tablelist">
      <li v-for="d in datasets" :key="d.id">
        <button class="chip" @click="addTable(d.table)">{{ d.table }}</button>
        <span>{{ d.columns.map((c) => c.name).join(', ') }}</span>
      </li>
    </ul>

    <textarea
      v-model="sql"
      class="editor"
      rows="8"
      spellcheck="false"
      aria-label="SQL query"
      placeholder="SELECT ... FROM ... JOIN ... ON ..."
      @keydown.ctrl.enter.prevent="run"
      @keydown.meta.enter.prevent="run"
    ></textarea>

    <div class="controls" style="margin-top: 0.8rem">
      <label>Save result as <input v-model="name" /></label>
      <button class="btn primary" :disabled="loading" @click="run">{{ loading ? 'Running…' : 'Run query' }}</button>
      <button class="btn" @click="example">Insert example</button>
    </div>
    <p class="hint">Ctrl+Enter runs the query. Only SELECT is allowed.</p>

    <p v-if="error" class="notice error" role="alert">{{ error }}</p>
    <p v-if="done" class="verdict" aria-live="polite">
      Created <b>{{ done.table }}</b>: {{ done.rows.toLocaleString() }} rows × {{ done.columns.length }} columns.
      <template v-if="done.truncated"> Capped at the first 100,000 rows.</template>
      <button class="btn" style="margin-left: 0.6rem" @click="emit('explore')">Explore result</button>
    </p>
  </section>
</template>
