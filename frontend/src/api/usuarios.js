import apiClient from "./client"
import { fetchAllPages } from "./pagination"

export const list = (params = {}) => apiClient.get("/usuarios/", { params })
export const listAll = (params = {}, options = {}) =>
  fetchAllPages((p) => apiClient.get("/usuarios/", { params: p }), params, options)
export const create = (data) => apiClient.post("/usuarios/", data)
export const update = (id, data) => apiClient.put(`/usuarios/${id}/`, data)
export const remove = (id) => apiClient.delete(`/usuarios/${id}/`)

export const vincularCondominio = (data) => apiClient.post("/usuarios-condominios/", data)

const usuariosApi = { list, listAll, create, update, remove, vincularCondominio }
export default usuariosApi
