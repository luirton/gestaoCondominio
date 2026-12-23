import apiClient from "./client"
import { fetchAllPages } from "./pagination"

export const list = (params = {}) => apiClient.get("/vinculos-unidade/", { params })
export const listAll = (params = {}, options = {}) =>
  fetchAllPages((p) => apiClient.get("/vinculos-unidade/", { params: p }), params, options)
export const create = (data) => apiClient.post("/vinculos-unidade/", data)
export const update = (id, data) => apiClient.put(`/vinculos-unidade/${id}/`, data)
export const remove = (id) => apiClient.delete(`/vinculos-unidade/${id}/`)

const vinculosApi = { list, listAll, create, update, remove }
export default vinculosApi
