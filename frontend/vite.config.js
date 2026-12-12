import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Requests to /api go to the Flask server, so the browser sees a single origin.
export default defineConfig({
  plugins: [vue()],
  server: { proxy: { '/api': 'http://127.0.0.1:5000' } },
})
