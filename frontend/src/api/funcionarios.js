import apiClient from "./client"
import { fetchAllPages } from "./pagination"

export const list = (params = {}) => apiClient.get("/funcionarios/", { params })
export const listAll = (params = {}, options = {}) =>
  fetchAllPages((p) => apiClient.get("/funcionarios/", { params: p }), params, options)
export const create = (data) => apiClient.post("/funcionarios/", data)
export const update = (id, data) => apiClient.put(`/funcionarios/${id}/`, data)
export const remove = (id) => apiClient.delete(`/funcionarios/${id}/`)

const funcionariosApi = { list, listAll, create, update, remove }
export default funcionariosApi
