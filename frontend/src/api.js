async function request(url, options) {
  const res = await fetch(url, options)
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`)
  return data
}

export function uploadCsv(file) {
  const body = new FormData()
  body.append('file', file)
  return request('/api/upload', { method: 'POST', body })
}

export async function loadSample() {
  const regions = await request('/api/sample/regions')
  const sales = await request('/api/sample')
  return [regions, sales]
}

export const listDatasets = () => request('/api/datasets')
export const deleteDataset = (id) => request(`/api/datasets/${id}`, { method: 'DELETE' })
export const runQuery = (sql, name) =>
  request('/api/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sql, name }),
  })

export function getRows(id, { page, size, sort, order }) {
  const params = new URLSearchParams({ page, size })
  if (sort) {
    params.set('sort', sort)
    params.set('order', order)
  }
  return request(`/api/datasets/${id}/rows?${params}`)
}

export const getColumn = (id, name) =>
  request(`/api/datasets/${id}/column/${encodeURIComponent(name)}`)

export const getCorrelation = (id) => request(`/api/datasets/${id}/correlation`)

const qs = (obj) =>
  new URLSearchParams(Object.entries(obj).filter(([, v]) => v)).toString()

export const getScatter = (id, p) => request(`/api/datasets/${id}/scatter?${qs(p)}`)
export const getAggregate = (id, p) => request(`/api/datasets/${id}/aggregate?${qs(p)}`)
export const trainModel = (id, target) =>
  request(`/api/datasets/${id}/model`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ target }),
  })
