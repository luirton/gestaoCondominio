/**
 * Configuração centralizada de rotas públicas de autenticação.
 * Para alterar o caminho do link de recuperação de senha em produção,
 * basta definir VITE_PASSWORD_RESET_PATH no arquivo .env do frontend
 * (e PASSWORD_RESET_PATH + FRONTEND_BASE_URL no .env do backend).
 */
export const PASSWORD_RESET_PATH =
  "/" + String(import.meta.env.VITE_PASSWORD_RESET_PATH || "/redefinir-senha").replace(/^\/+|\/+$/g, "")
