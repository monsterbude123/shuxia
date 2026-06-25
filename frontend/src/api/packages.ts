/** 亚文化包 API */
import api from './client'
import type { AxiosResponse } from 'axios'

export interface Package {
  id: string
  name: string
  description?: string
  status?: string
  version?: string
  created_at?: string
  [key: string]: unknown
}

export function listPackages(): Promise<AxiosResponse<{ packages: Package[]; total: number }>> {
  return api.get('/packages')
}

export function getPackage(packageId: string): Promise<AxiosResponse<Package>> {
  return api.get(`/packages/${packageId}`)
}
