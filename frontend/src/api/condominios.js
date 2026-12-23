import apiClient from "./client"
import { fetchAllPages } from "./pagination"

export const list = (params = {}) => apiClient.get("/condominios/", { params })
export const listAll = (params = {}, options = {}) =>
  fetchAllPages((p) => apiClient.get("/condominios/", { params: p }), params, options)
export const create = (data) => apiClient.post("/condominios/", data)
export const update = (id, data) => apiClient.put(`/condominios/${id}/`, data)
export const remove = (id) => apiClient.delete(`/condominios/${id}/`)

const condominiosApi = { list, listAll, create, update, remove }
export default condominiosApi
