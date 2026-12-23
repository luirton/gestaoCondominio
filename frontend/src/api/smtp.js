import apiClient from "./client"

export const getAtual = () => apiClient.get("/configuracoes-smtp/atual/")
export const saveAtual = (payload) => apiClient.post("/configuracoes-smtp/atual/", payload)
export const testar = (payload) => apiClient.post("/configuracoes-smtp/testar/", payload)
export const remove = (id) => apiClient.delete(`/configuracoes-smtp/${id}/`)

const smtpApi = { getAtual, saveAtual, testar, remove }
export default smtpApi
