async function request(path = '', { body, missingAsNull, ...options } = {}) {
  const response = await fetch(`/api/employees${path}`, {
    ...options,
    ...(body && {
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  })

  if (!response.ok) {
    if (response.status === 404 && missingAsNull) return null

    const isJson = response.headers.get('content-type')?.includes('application/json')
    const detail = isJson ? (await response.json()).detail : null
    const message = Array.isArray(detail)
      ? detail.map(({ loc, msg }) => `${loc.at(-1)}: ${msg}`).join('; ')
      : detail
    throw new Error(message || `Request failed (HTTP ${response.status}).`)
  }

  return response.json()
}

export const listEmployees = (signal) => request('', { signal })
export const findEmployee = (id) => request(`/${encodeURIComponent(id)}`, { missingAsNull: true })
export const addEmployee = (body) => request('', { method: 'POST', body })
export const editEmployee = (id, body) => request(`/${id}`, { method: 'PUT', body })
export const removeEmployee = (id) => request(`/${id}`, { method: 'DELETE' })
