import apiClient from "./client"
import { fetchAllPages } from "./pagination"

export const list = (params = {}) => apiClient.get("/unidades/", { params })
export const listAll = (params = {}, options = {}) =>
  fetchAllPages((p) => apiClient.get("/unidades/", { params: p }), params, options)
export const create = (data) => apiClient.post("/unidades/", data)
export const update = (id, data) => apiClient.put(`/unidades/${id}/`, data)
export const remove = (id) => apiClient.delete(`/unidades/${id}/`)

const unidadesApi = { list, listAll, create, update, remove }
export default unidadesApi
