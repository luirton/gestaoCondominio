import apiClient from "./client"

export const getStats = (params = {}) => apiClient.get("/dashboard/stats/", { params })

const dashboardApi = { getStats }
export default dashboardApi
