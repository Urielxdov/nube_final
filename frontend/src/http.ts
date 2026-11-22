export class ApiError extends Error {
  constructor(public status: number, detail: string) {
    super(detail)
  }
}

export async function request<T>(path: string, token?: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', 'Bearer ' + token)
  const response = await fetch('/api' + path, { ...options, headers })
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const message = data?.errores?.[0]?.mensaje ?? data?.detail
    throw new ApiError(response.status, typeof message === 'string' ? message : 'El servicio no está disponible. Intenta de nuevo.')
  }
  return data as T
}

export function errorMessage(error: unknown) {
  return error instanceof ApiError ? error.message : 'No se pudo completar la solicitud. Revisa tu conexión e intenta de nuevo.'
}

export function query(values: Record<string, string | number | undefined>) {
  const params = new URLSearchParams()
  Object.entries(values).forEach(([key, value]) => {
    if (value !== undefined && value !== '') params.set(key, String(value))
  })
  return '?' + params.toString()
}
