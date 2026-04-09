import api from './api'

export const getDashboard = () =>
  api.get('/empresas/dashboard').then((r) => r.data)

export const buscarPorCNPJ = (cnpj) =>
  api.get(`/empresas/${cnpj}`).then((r) => r.data.empresa)

export const listarEmpresas = (params) =>
  api.get('/empresas', { params }).then((r) => r.data)

export const getDossie = (empresaId, usuarioId) =>
  api.get(`/empresas/${empresaId}/dossie`, { params: { usuario_id: usuarioId } }).then((r) => r.data)

export const scanLMS = (empresaId, website) =>
  api.post(`/empresas/${empresaId}/lms/scan`, null, { params: website ? { website } : {} }).then((r) => r.data)

export const getLMSHistorico = (empresaId) =>
  api.get(`/empresas/${empresaId}/lms`).then((r) => r.data)

export const buscarDecisores = (empresaId, usuarioId) =>
  api.post(`/empresas/${empresaId}/decisores/buscar`, null, {
    params: { usuario_id: usuarioId },
  }).then((r) => r.data)

export const listarDecisores = (empresaId, usuarioId) =>
  api.get(`/empresas/${empresaId}/decisores`, { params: { usuario_id: usuarioId } }).then((r) => r.data)

export const atualizarEmpresa = (cnpj) =>
  api.post(`/empresas/${cnpj}/atualizar`).then((r) => r.data.empresa)

export const atualizarWebsite = (empresaId, website) =>
  api.patch(`/empresas/${empresaId}/website`, { website }).then((r) => r.data)

export const buscarMencoesLMS = (empresaId) =>
  api.post(`/empresas/${empresaId}/lms/mencoes`).then((r) => r.data)

export const gerarAnaliseIA = (empresaId) =>
  api.post(`/empresas/${empresaId}/analise-ia`).then((r) => r.data)

export const importarEmpresa = (cnpj) =>
  api.post('/prospeccao/importar', { cnpj }).then((r) => r.data)
