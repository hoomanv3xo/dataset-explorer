<script setup>
import { ref } from 'vue'
import { uploadCsv, loadSample } from '../api'

const emit = defineEmits(['loaded'])
const loading = ref(false)
const error = ref('')
const dragging = ref(false)

async function run(task) {
  loading.value = true
  error.value = ''
  try {
    const result = await task()
    emit('loaded', Array.isArray(result) ? result : [result])
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

const onFile = (file) => file && run(() => uploadCsv(file))

function onDrop(e) {
  dragging.value = false
  onFile(e.dataTransfer.files[0])
}
</script>

<template>
  <section
    class="upload"
    :class="{ dragging }"
    @dragover.prevent="dragging = true"
    @dragleave="dragging = false"
    @drop.prevent="onDrop"
  >
    <h2>Drop a CSV here</h2>
    <p>Up to 10 MB each. Load several files to join them with SQL. Nothing is kept after the server restarts.</p>
    <div class="actions">
      <label class="btn primary">
        Choose file
        <input type="file" accept=".csv" hidden @change="onFile($event.target.files[0])" />
      </label>
      <button class="btn" :disabled="loading" @click="run(loadSample)">Try sample data</button>
    </div>
    <p v-if="loading">Reading dataset…</p>
    <p v-if="error" class="notice error" role="alert">{{ error }}</p>
  </section>
</template>
