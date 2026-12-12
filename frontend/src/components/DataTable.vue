<script setup>
import { ref, watch, computed } from 'vue'
import { getRows } from '../api'

const props = defineProps({ dataset: { type: Object, required: true } })

const size = 15
const page = ref(1)
const sort = ref('')
const order = ref('asc')
const rows = ref([])
const total = ref(0)
const loading = ref(false)
const error = ref('')

const pages = computed(() => Math.max(1, Math.ceil(total.value / size)))
const kinds = computed(() =>
  Object.fromEntries(props.dataset.columns.map((c) => [c.name, c.kind]))
)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await getRows(props.dataset.id, {
      page: page.value,
      size,
      sort: sort.value,
      order: order.value,
    })
    rows.value = data.rows
    total.value = data.total
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function sortBy(name) {
  if (sort.value === name) order.value = order.value === 'asc' ? 'desc' : 'asc'
  else {
    sort.value = name
    order.value = 'asc'
  }
  page.value = 1
}

watch([page, sort, order], load, { immediate: true })
</script>

<template>
  <section>
    <p v-if="error" class="notice error" role="alert">{{ error }}</p>
    <div class="scroll" :class="{ busy: loading }">
      <table>
        <thead>
          <tr>
            <th
              v-for="c in dataset.columns"
              :key="c.name"
              :aria-sort="sort === c.name ? (order === 'asc' ? 'ascending' : 'descending') : 'none'"
            >
              <button @click="sortBy(c.name)">
                {{ c.name }}
                <span v-if="sort === c.name">{{ order === 'asc' ? '↑' : '↓' }}</span>
              </button>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in rows" :key="i">
            <td
              v-for="c in dataset.columns"
              :key="c.name"
              :class="{ num: kinds[c.name] === 'numeric', missing: row[c.name] === null }"
            >
              {{ row[c.name] ?? '—' }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="pager">
      <button class="btn" :disabled="page <= 1" @click="page--">Previous</button>
      <span>Page {{ page }} of {{ pages }} · {{ total.toLocaleString() }} rows</span>
      <button class="btn" :disabled="page >= pages" @click="page++">Next</button>
    </div>
  </section>
</template>
