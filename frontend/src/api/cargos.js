import apiClient from "./client"
import { fetchAllPages } from "./pagination"

export const list = (params = {}) => apiClient.get("/cargos-condominiais/", { params })
export const listAll = (params = {}, options = {}) =>
  fetchAllPages((p) => apiClient.get("/cargos-condominiais/", { params: p }), params, options)
export const create = (data) => apiClient.post("/cargos-condominiais/", data)
export const update = (id, data) => apiClient.put(`/cargos-condominiais/${id}/`, data)
export const remove = (id) => apiClient.delete(`/cargos-condominiais/${id}/`)

const cargosApi = { list, listAll, create, update, remove }
export default cargosApi
