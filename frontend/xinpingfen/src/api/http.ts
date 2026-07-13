import type { AxiosResponse } from 'axios'

export interface ApiEnvelope<T> {
  code: number | string
  message: string
  data: T
}

export async function unwrap<T>(promise: Promise<AxiosResponse<ApiEnvelope<T>>>): Promise<T> {
  const response = await promise
  return response.data.data
}

export function filenameFromDisposition(disposition?: string): string {
  if (!disposition) return 'export.xlsx'
  const encoded = disposition.match(/filename\*=UTF-8''([^;]+)/i)?.[1]
  if (encoded) return decodeURIComponent(encoded)
  const plain = disposition.match(/filename="?([^";]+)"?/i)?.[1]
  return plain || 'export.xlsx'
}
