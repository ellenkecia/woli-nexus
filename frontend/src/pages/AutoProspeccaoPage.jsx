import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import Layout from '../components/Layout'
import { useToast } from '../components/Toast'
import * as svc from '../services/autoProspeccao'

function errMsg(e) {
  const detail = e?.response?.data?.detail
  if (!detail) return e.message || 'Erro desconhecido'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map(d => d.msg || JSON.stringify(d)).join(' | ')
  return JSON.stringify(detail)
}

const UFS = ['AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS',
             'MG','PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC','SP','SE','TO']

const PORTES_LISTA = [
  { codigo: 'ME',     label: 'Micro'   },
  { codigo: 'EPP',    label: 'Pequena' },
  { codigo: 'MEDIO',  label: 'Médio'   },
  { codigo: 'DEMAIS', label: 'Grande'  },
]

const CAPITAL_OPCOES = [
  { value: '',         label: 'Qualquer'       },
  { value: '100000',   label: 'Acima R$ 100k'  },
  { value: '500000',   label: 'Acima R$ 500k'  },
  { value: '1000000',  label: 'Acima R$ 1M'    },
  { value: '5000000',  label: 'Acima R$ 5M'    },
  { value: '10000000', label: 'Acima R$ 10M'   },
]

function FiltroModal({ filtro, onSave, onClose, cnaesWoli }) {
  const [form, setForm] = useState({
    id:             filtro?.id             ?? null,
    nome:           filtro?.nome           ?? '',
    cnae:           filtro?.cnae           ?? '',
    uf:             filtro?.uf             ?? '',
    municipio:      filtro?.municipio      ?? '',
    portes:         filtro?.portes         ?? '',
    capital_minimo: filtro?.capital_minimo ?? '',
    ativo:          filtro?.ativo          ?? true,
  })

  const portesSel = form.portes ? form.portes.split(',').filter(Boolean) : []
  function togglePorte(codigo) {
    const novo = portesSel.includes(codigo)
      ? portesSel.filter(p => p !== codigo)
      : [...portesSel, codigo]
    setForm({ ...form, portes: novo.join(',') })
  }

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-900 border border-gray-700 rounded-xl w-full max-w-lg p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-white">{filtro?.id ? 'Editar Filtro' : 'Novo Filtro'}</h3>
          <button onClick={onClose} className="text-gray-500 hover:text-white">✕</button>
        </div>

        <div className="space-y-3">
          <div>
            <label className="text-xs text-gray-400 mb-1 block">Nome do filtro *</label>
            <input value={form.nome} onChange={e => setForm({...form, nome: e.target.value})}
              placeholder="Ex: Transporte MT - Médio e Grande"
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500" />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">CNAE</label>
              <input value={form.cnae} onChange={e => setForm({...form, cnae: e.target.value})}
                placeholder="Ex: 4921302"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500" />
              {cnaesWoli?.length > 0 && (
                <div className="flex flex-wrap gap-1 mt-1">
                  {cnaesWoli.slice(0,5).map(c => (
                    <button key={c.cnae} onClick={() => setForm({...form, cnae: c.cnae, nome: form.nome || c.cnae_descricao})}
                      className="text-xs bg-violet-900/40 border border-violet-700/50 text-violet-400 hover:text-white rounded px-1.5 py-0.5"
                      title={`${c.cnae_descricao} (${c.total_clientes} clientes Woli)`}>
                      ⭐ {c.cnae}
                    </button>
                  ))}
                </div>
              )}
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Estado</label>
              <select value={form.uf} onChange={e => setForm({...form, uf: e.target.value})}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500">
                <option value="">Todos</option>
                {UFS.map(u => <option key={u} value={u}>{u}</option>)}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Município</label>
              <input value={form.municipio} onChange={e => setForm({...form, municipio: e.target.value})}
                placeholder="Ex: Cuiabá"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500" />
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Capital Mínimo</label>
              <select value={form.capital_minimo} onChange={e => setForm({...form, capital_minimo: e.target.value})}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500">
                {CAPITAL_OPCOES.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            </div>
          </div>

          <div>
            <label className="text-xs text-gray-400 mb-1.5 block">Porte</label>
            <div className="flex gap-2">
              {PORTES_LISTA.map(p => (
                <button key={p.codigo} onClick={() => togglePorte(p.codigo)}
                  className={`text-xs rounded-full px-3 py-1 border transition-colors ${portesSel.includes(p.codigo) ? 'bg-blue-600 border-blue-500 text-white' : 'bg-gray-800 border-gray-700 text-gray-400 hover:text-white'}`}>
                  {p.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <button onClick={onClose} className="px-4 py-2 text-sm text-gray-400 hover:text-white border border-gray-700 rounded-lg">Cancelar</button>
          <button onClick={() => onSave(form)} disabled={!form.nome.trim()}
            className="px-5 py-2 text-sm font-medium bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-white rounded-lg">
            Salvar
          </button>
        </div>
      </div>
    </div>
  )
}

function NivelBadge({ nivel }) {
  const cfg = { info: 'text-gray-400', warn: 'text-yellow-400', erro: 'text-red-400' }
  return <span className={`text-xs font-mono ${cfg[nivel] || 'text-gray-400'}`}>[{nivel}]</span>
}

export default function AutoProspeccaoPage() {
  const toast = useToast()
  const qc = useQueryClient()
  const [modalFiltro, setModalFiltro] = useState(null)

  const { data: filtrosData, isLoading: loadingFiltros } = useQuery({
    queryKey: ['auto-filtros'],
    queryFn: svc.listFiltros,
  })

  const { data: cnaesData } = useQuery({
    queryKey: ['cnaes-woli'],
    queryFn: svc.getCnaesWoli,
  })

  const { data: statusData } = useQuery({
    queryKey: ['auto-status'],
    queryFn: svc.getStatus,
    refetchInterval: (query) => query.state.data?.em_andamento ? 3000 : false,
  })

  const upsertFiltroMut = useMutation({
    mutationFn: svc.upsertFiltro,
    onSuccess: () => { toast({ type: 'success', message: 'Filtro salvo!' }); qc.invalidateQueries(['auto-filtros']); setModalFiltro(null) },
    onError: (e) => toast({ type: 'error', message: errMsg(e) }),
  })

  const deleteFiltroMut = useMutation({
    mutationFn: svc.deleteFiltro,
    onSuccess: () => { toast({ type: 'success', message: 'Filtro removido.' }); qc.invalidateQueries(['auto-filtros']) },
    onError: (e) => toast({ type: 'error', message: errMsg(e) }),
  })

  const executarMut = useMutation({
    mutationFn: svc.executar,
    onSuccess: (d) => {
      if (d.erro) { toast({ type: 'error', message: d.erro }); return }
      toast({ type: 'success', message: `Execução iniciada! ${d.filtros} filtros em fila.` })
      qc.invalidateQueries(['auto-status'])
    },
    onError: (e) => toast({ type: 'error', message: errMsg(e) }),
  })

  const filtros     = filtrosData?.filtros || []
  const cnaesWoli   = cnaesData?.cnaes || []
  const execucao    = statusData?.execucao || {}
  const logs        = statusData?.logs || []
  const emAndamento = statusData?.em_andamento

  return (
    <Layout>
      <div className="max-w-5xl mx-auto space-y-6">

        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Prospecção Automática</h1>
            <p className="text-sm text-gray-400 mt-0.5">
              Filtros de busca via GPT ·{' '}
              <Link to="/configuracoes" className="text-blue-400 hover:text-blue-300">Configurações</Link>
            </p>
          </div>
          <button
            onClick={() => executarMut.mutate()}
            disabled={emAndamento || executarMut.isPending}
            className="flex items-center gap-2 px-5 py-2.5 bg-green-700 hover:bg-green-600 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium rounded-lg transition-colors"
          >
            {emAndamento ? (
              <><svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" strokeDasharray="31.4" strokeDashoffset="15" /></svg>Rodando...</>
            ) : (
              <><svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>Executar Agora</>
            )}
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

          {/* Coluna esquerda: CNAEs dos clientes Woli */}
          {cnaesWoli.length > 0 && (
            <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
              <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider mb-3">CNAEs dos Clientes Woli</h2>
              <div className="space-y-2">
                {cnaesWoli.map(c => (
                  <div key={c.cnae} className="flex items-center justify-between">
                    <div>
                      <p className="text-xs text-gray-300">{c.cnae_descricao || c.cnae}</p>
                      <p className="text-xs text-gray-600 font-mono">{c.cnae}</p>
                    </div>
                    <span className="text-xs text-violet-400 font-medium">{c.total_clientes}x</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Coluna direita: filtros + execução */}
          <div className={`space-y-4 ${cnaesWoli.length > 0 ? 'lg:col-span-2' : 'lg:col-span-3'}`}>

            {/* Filtros */}
            <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">Filtros de Busca</h2>
                <button onClick={() => setModalFiltro({})}
                  className="text-xs bg-gray-800 hover:bg-gray-700 border border-gray-700 text-gray-300 hover:text-white px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1">
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" /></svg>
                  Novo Filtro
                </button>
              </div>

              {loadingFiltros ? (
                <p className="text-gray-500 text-sm">Carregando...</p>
              ) : filtros.length === 0 ? (
                <div className="text-center py-8">
                  <p className="text-gray-500 text-sm">Nenhum filtro configurado.</p>
                  <button onClick={() => setModalFiltro({})} className="text-blue-400 hover:text-blue-300 text-sm mt-1">
                    + Adicionar primeiro filtro
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  {filtros.map(f => (
                    <div key={f.id} className={`flex items-center gap-3 p-3 rounded-lg border ${f.ativo ? 'bg-gray-800/50 border-gray-700' : 'bg-gray-900 border-gray-800 opacity-50'}`}>
                      <div className={`w-2 h-2 rounded-full flex-shrink-0 ${f.ativo ? 'bg-green-500' : 'bg-gray-600'}`} />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm text-white font-medium truncate">{f.nome}</p>
                        <div className="flex flex-wrap gap-2 mt-0.5">
                          {f.cnae      && <span className="text-xs text-gray-500 font-mono">CNAE: {f.cnae}</span>}
                          {f.uf        && <span className="text-xs text-gray-500">UF: {f.uf}</span>}
                          {f.municipio && <span className="text-xs text-gray-500">{f.municipio}</span>}
                          {f.portes    && <span className="text-xs text-gray-500">Porte: {f.portes}</span>}
                          {f.capital_minimo && <span className="text-xs text-gray-500">Cap ≥ R$ {Number(f.capital_minimo).toLocaleString('pt-BR')}</span>}
                        </div>
                      </div>
                      <div className="flex-shrink-0 text-right">
                        {f.total_importadas > 0 && (
                          <p className="text-xs text-green-400 font-medium">{f.total_importadas} importadas</p>
                        )}
                        {f.ultima_execucao && (
                          <p className="text-xs text-gray-600">{new Date(f.ultima_execucao).toLocaleDateString('pt-BR')}</p>
                        )}
                      </div>
                      <div className="flex gap-1">
                        <button onClick={() => setModalFiltro(f)} className="text-gray-500 hover:text-white p-1 rounded transition-colors">
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" /></svg>
                        </button>
                        <button onClick={() => deleteFiltroMut.mutate(f.id)} className="text-gray-500 hover:text-red-400 p-1 rounded transition-colors">
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" /></svg>
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Última execução */}
            {execucao?.id && (
              <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <h2 className="text-sm font-semibold text-gray-300 uppercase tracking-wider">Última Execução</h2>
                  <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                    execucao.status === 'rodando'   ? 'bg-blue-900/50 text-blue-400' :
                    execucao.status === 'concluido' ? 'bg-green-900/50 text-green-400' :
                    execucao.status === 'erro'      ? 'bg-red-900/50 text-red-400' :
                    'bg-gray-800 text-gray-400'
                  }`}>{execucao.status}</span>
                </div>

                <div className="grid grid-cols-4 gap-2 mb-4">
                  {[
                    { label: 'Vistas',     value: execucao.total_vistas,     color: 'text-gray-300' },
                    { label: 'Importadas', value: execucao.total_importadas, color: 'text-green-400' },
                    { label: 'Puladas',    value: execucao.total_puladas,    color: 'text-yellow-400' },
                    { label: 'Erros',      value: execucao.total_erros,      color: 'text-red-400' },
                  ].map(s => (
                    <div key={s.label} className="bg-gray-800 rounded-lg p-2 text-center">
                      <p className={`text-xl font-bold ${s.color}`}>{s.value ?? 0}</p>
                      <p className="text-xs text-gray-500">{s.label}</p>
                    </div>
                  ))}
                </div>

                <div className="bg-gray-950 rounded-lg p-3 h-48 overflow-y-auto font-mono space-y-1">
                  {logs.length === 0 ? (
                    <p className="text-gray-600 text-xs">Nenhum log ainda.</p>
                  ) : logs.map(l => (
                    <div key={l.id} className="flex gap-2 text-xs">
                      <span className="text-gray-600 flex-shrink-0">
                        {new Date(l.registrado_em).toLocaleTimeString('pt-BR')}
                      </span>
                      <NivelBadge nivel={l.nivel} />
                      <span className={`${l.nivel === 'erro' ? 'text-red-300' : l.nivel === 'warn' ? 'text-yellow-300' : 'text-gray-300'}`}>
                        {l.mensagem}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {modalFiltro !== null && (
        <FiltroModal
          filtro={modalFiltro}
          cnaesWoli={cnaesWoli}
          onSave={(dados) => upsertFiltroMut.mutate({
            ...dados,
            capital_minimo: dados.capital_minimo !== '' ? Number(dados.capital_minimo) : null,
            cnae:      dados.cnae      || null,
            uf:        dados.uf        || null,
            municipio: dados.municipio || null,
            portes:    dados.portes    || null,
          })}
          onClose={() => setModalFiltro(null)}
        />
      )}
    </Layout>
  )
}
