export async function authRequest(action, values) {
  const options = values ? {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(values),
  } : {}
  const response = await fetch(`/api/auth/${action}`, options)
  if (!response.headers.get('content-type')?.includes('application/json'))
    throw new Error('The account service is unavailable. Please try again later.')
  const data = await response.json()
  if (!response.ok) throw new Error(data.error)
  return data
}
