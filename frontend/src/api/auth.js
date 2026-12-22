import apiClient from "./client"

export const getMe = () => apiClient.get("/auth/me/")
export const requestPasswordReset = (payload) => apiClient.post("/auth/password-reset/", payload)
export const validatePasswordReset = (params) => apiClient.get("/auth/password-reset-confirm/", { params })
export const confirmPasswordReset = (payload) => apiClient.post("/auth/password-reset-confirm/", payload)

const authApi = { getMe, requestPasswordReset, validatePasswordReset, confirmPasswordReset }
export default authApi
