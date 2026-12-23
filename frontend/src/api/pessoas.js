import apiClient from "./client"
import { fetchAllPages } from "./pagination"

export const list = (params = {}) => apiClient.get("/pessoas/", { params })
export const listAll = (params = {}, options = {}) =>
  fetchAllPages((p) => apiClient.get("/pessoas/", { params: p }), params, options)
export const create = (data) => apiClient.post("/pessoas/", data)
export const update = (id, data) => apiClient.put(`/pessoas/${id}/`, data)
export const remove = (id) => apiClient.delete(`/pessoas/${id}/`)

const pessoasApi = { list, listAll, create, update, remove }
export default pessoasApi
