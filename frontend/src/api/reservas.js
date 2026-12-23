import apiClient from "./client"

export const listEspacos = (params = {}) => apiClient.get("/espacos-comuns/", { params })
export const createEspaco = (data) => apiClient.post("/espacos-comuns/", data)
export const updateEspaco = (id, data) => apiClient.patch(`/espacos-comuns/${id}/`, data)
export const listReservas = (params = {}) => apiClient.get("/reservas-espacos/", { params })
export const createReserva = (data) => apiClient.post("/reservas-espacos/", data)
export const reagendarReserva = (id, data) => apiClient.post(`/reservas-espacos/${id}/reagendar/`, data)
export const cancelarOuRecusarReserva = (id, endpoint, data) => apiClient.post(`/reservas-espacos/${id}/${endpoint}/`, data)
export const aprovarReserva = (id) => apiClient.post(`/reservas-espacos/${id}/aprovar/`)
export const listBloqueios = (params = {}) => apiClient.get("/bloqueios-espacos/", { params })
export const createBloqueio = (data) => apiClient.post("/bloqueios-espacos/", data)
export const removeBloqueio = (id) => apiClient.delete(`/bloqueios-espacos/${id}/`)

const reservasApi = { listEspacos, createEspaco, updateEspaco, listReservas, createReserva, reagendarReserva, cancelarOuRecusarReserva, aprovarReserva, listBloqueios, createBloqueio, removeBloqueio }
export default reservasApi
