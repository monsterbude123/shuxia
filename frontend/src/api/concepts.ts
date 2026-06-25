import api from './client'

export interface ConceptData {
  name: string
  provenance: string
  category: string
  canonical: string
  defined_in: string
  keywords: string[]
  deprecated_aliases: string[]
  related: string[]
}

export interface ConceptListResponse {
  total: number
  concepts: Record<string, ConceptData>
}

export interface CreateConceptPayload {
  name: string
  provenance: string
  category: string
  canonical: string
  defined_in: string
  keywords?: string[]
  deprecated_aliases?: string[]
  related?: string[]
}

export interface UpdateConceptPayload {
  provenance?: string
  category?: string
  canonical?: string
  defined_in?: string
  keywords?: string[]
  deprecated_aliases?: string[]
  related?: string[]
}

export function listConcepts(packageId: string) {
  return api.get<ConceptListResponse>(`/packages/${packageId}/concepts`)
}

export function searchConcepts(packageId: string, q: string) {
  return api.get<ConceptListResponse>(`/packages/${packageId}/concepts/search`, { params: { q } })
}

export function getConcept(packageId: string, name: string) {
  return api.get<ConceptData>(`/packages/${packageId}/concepts/${encodeURIComponent(name)}`)
}

export function createConcept(packageId: string, payload: CreateConceptPayload) {
  return api.post(`/packages/${packageId}/concepts`, payload)
}

export function updateConcept(packageId: string, name: string, payload: UpdateConceptPayload) {
  return api.put(`/packages/${packageId}/concepts/${encodeURIComponent(name)}`, payload)
}

export function deleteConcept(packageId: string, name: string) {
  return api.delete(`/packages/${packageId}/concepts/${encodeURIComponent(name)}`)
}
