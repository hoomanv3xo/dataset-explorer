<script setup>
import { ref, computed, onMounted } from 'vue'
import UploadPanel from './components/UploadPanel.vue'
import DataTable from './components/DataTable.vue'
import ColumnPanel from './components/ColumnPanel.vue'
import ScatterPlot from './components/ScatterPlot.vue'
import GroupBy from './components/GroupBy.vue'
import CorrelationMatrix from './components/CorrelationMatrix.vue'
import ModelPanel from './components/ModelPanel.vue'
import SqlPanel from './components/SqlPanel.vue'
import { listDatasets, deleteDataset } from './api'

const datasets = ref([])
const activeId = ref(null)
const showUpload = ref(false)
const tab = ref('data')
const tabs = [
  { id: 'data', label: 'Data', view: DataTable },
  { id: 'columns', label: 'Columns', view: ColumnPanel },
  { id: 'scatter', label: 'Scatter', view: ScatterPlot },
  { id: 'groups', label: 'Group by', view: GroupBy },
  { id: 'correlations', label: 'Correlations', view: CorrelationMatrix },
  { id: 'model', label: 'Model', view: ModelPanel },
  { id: 'sql', label: 'SQL' },
]

const dataset = computed(() => datasets.value.find((d) => d.id === activeId.value) ?? null)
const uploading = computed(() => showUpload.value || !datasets.value.length)

function add(list) {
  datasets.value.push(...list)
  activeId.value = list[list.length - 1].id
}

function onLoaded(list) {
  add(list)
  showUpload.value = false
  tab.value = 'data'
}

async function remove(id) {
  try {
    await deleteDataset(id)
  } catch {
    /* already gone */
  }
  datasets.value = datasets.value.filter((d) => d.id !== id)
  if (activeId.value === id) activeId.value = datasets.value[0]?.id ?? null
}

// Restore datasets the server still holds after a page refresh
onMounted(async () => {
  try {
    datasets.value = await listDatasets()
    activeId.value = datasets.value[0]?.id ?? null
  } catch {
    /* backend not reachable yet */
  }
})
</script>

<template>
  <main class="shell">
    <header class="top">
      <h1>Dataset explorer</h1>
      <button v-if="datasets.length && !uploading" class="btn" @click="showUpload = true">Add dataset</button>
      <button v-else-if="datasets.length" class="btn" @click="showUpload = false">Cancel</button>
    </header>

    <UploadPanel v-if="uploading" @loaded="onLoaded" />

    <template v-else>
      <ul class="chips">
        <li v-for="d in datasets" :key="d.id" :class="{ active: d.id === activeId }">
          <button class="pick" @click="activeId = d.id">
            {{ d.name }}<small>{{ d.table }}</small>
          </button>
          <button class="x" :aria-label="`Remove ${d.name}`" @click="remove(d.id)">×</button>
        </li>
      </ul>

      <template v-if="dataset">
        <section class="stats">
          <div><b>{{ dataset.rows.toLocaleString() }}</b><span>rows</span></div>
          <div><b>{{ dataset.columns.length }}</b><span>columns</span></div>
          <div><b>{{ dataset.missing_cells.toLocaleString() }}</b><span>missing cells</span></div>
          <div><b>{{ dataset.duplicate_rows.toLocaleString() }}</b><span>duplicate rows</span></div>
        </section>

        <nav class="tabs" role="tablist">
          <button
            v-for="t in tabs"
            :key="t.id"
            role="tab"
            :aria-selected="tab === t.id"
            @click="tab = t.id"
          >
            {{ t.label }}
          </button>
        </nav>

        <template v-for="t in tabs" :key="t.id">
          <component :is="t.view" v-if="t.view && tab === t.id" :key="dataset.id" :dataset="dataset" />
        </template>
        <SqlPanel
          v-show="tab === 'sql'"
          :datasets="datasets"
          @created="add([$event])"
          @explore="tab = 'data'"
        />
      </template>
    </template>
  </main>
</template>
