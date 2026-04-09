import api from './api'

export const getConfig        = ()       => api.get('/auto-prospeccao/config').then(r => r.data)
export const saveConfig       = (data)   => api.post('/auto-prospeccao/config', data).then(r => r.data)
export const listFiltros      = ()       => api.get('/auto-prospeccao/filtros').then(r => r.data)
export const upsertFiltro     = (data)   => api.post('/auto-prospeccao/filtros', data).then(r => r.data)
export const deleteFiltro     = (id)     => api.delete(`/auto-prospeccao/filtros/${id}`).then(r => r.data)
export const getCnaesWoli     = ()       => api.get('/auto-prospeccao/cnaes-clientes-woli').then(r => r.data)
export const executar         = ()       => api.post('/auto-prospeccao/executar').then(r => r.data)
export const getStatus        = ()       => api.get('/auto-prospeccao/status').then(r => r.data)
