import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'
import { importarEmpresa } from '../services/empresas'
import { useToast } from '../components/Toast'

function parseCNPJs(texto) {
  const vistos = new Set()
  const result = []
  for (const c of texto.split(/[\n,;\s]+/)) {
    const limpo = c.replace(/\D/g, '')
    if (limpo.length === 14 && !vistos.has(limpo)) {
      vistos.add(limpo)
      result.push(limpo)
    }
  }
  return result
}

function fmtCNPJ(c) {
  c = c.replace(/\D/g, '')
  return c.length === 14
    ? `${c.slice(0,2)}.${c.slice(2,5)}.${c.slice(5,8)}/${c.slice(8,12)}-${c.slice(12)}`
    : c
}

const STATUS_CFG = {
  pendente:   { label: 'Aguardando', color: 'text-gray-400',   dot: 'bg-gray-500'               },
  importando: { label: 'Importando', color: 'text-blue-400',   dot: 'bg-blue-500 animate-pulse' },
  importado:  { label: 'Importado',  color: 'text-green-400',  dot: 'bg-green-500'              },
  ja_existe:  { label: 'Já existe',  color: 'text-yellow-400', dot: 'bg-yellow-500'             },
  erro:       { label: 'Erro',       color: 'text-red-400',    dot: 'bg-red-500'                },
}

function StatusBadge({ status }) {
  const cfg = STATUS_CFG[status] || STATUS_CFG.pendente
  return (
    <span className={`flex items-center gap-1.5 text-xs font-medium ${cfg.color}`}>
      <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${cfg.dot}`} />
      {cfg.label}
    </span>
  )
}

export default function ProspeccaoPage() {
  const navigate = useNavigate()
  const toast    = useToast()

  const [texto, setTexto]     = useState('')
  const [itens, setItens]     = useState([])
  const [rodando, setRodando] = useState(false)

  const cnpjs = parseCNPJs(texto)

  async function iniciar() {
    if (!cnpjs.length) return
    const lista = cnpjs.map((cnpj) => ({ cnpj, status: 'pendente', empresa: null, msg: '' }))
    setItens(lista)
    setRodando(true)

    for (let i = 0; i < lista.length; i++) {
      setItens((prev) => prev.map((it, idx) => idx === i ? { ...it, status: 'importando' } : it))
      try {
        const res = await importarEmpresa(lista[i].cnpj)
        const status = ['noop', 'atualizado'].includes(res.operacao) ? 'ja_existe' : 'importado'
        setItens((prev) => prev.map((it, idx) =>
          idx === i ? { ...it, status, empresa: res.empresa, msg: status === 'ja_existe' ? 'Já está no Nexus' : 'Importado' } : it
        ))
      } catch (err) {
        const msg = err?.response?.data?.detail || err.message
        setItens((prev) => prev.map((it, idx) => idx === i ? { ...it, status: 'erro', msg } : it))
      }
      if (i < lista.length - 1) await new Promise((r) => setTimeout(r, 600))
    }

    setRodando(false)
    toast({ type: 'success', message: 'Importação concluída!' })
  }

  const resumo = itens.length ? {
    importado: itens.filter((i) => i.status === 'importado').length,
    ja_existe: itens.filter((i) => i.status === 'ja_existe').length,
    erro:      itens.filter((i) => i.status === 'erro').length,
    pendente:  itens.filter((i) => ['pendente','importando'].includes(i.status)).length,
  } : null

  return (
    <Layout>
      <div className="max-w-4xl mx-auto space-y-6">

        <div>
          <h1 className="text-2xl font-bold text-white">Importação em Lote</h1>
          <p className="text-sm text-gray-400 mt-0.5">
            Cole CNPJs para importar para o Nexus com firmografia completa
          </p>
        </div>

        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <label className="text-sm font-medium text-gray-300">CNPJs para importar</label>
            {cnpjs.length > 0 && (
              <span className="text-xs text-blue-400">
                {cnpjs.length} CNPJ{cnpjs.length > 1 ? 's' : ''} detectado{cnpjs.length > 1 ? 's' : ''}
              </span>
            )}
          </div>

          <textarea
            value={texto}
            onChange={(e) => { setTexto(e.target.value); setItens([]) }}
            placeholder={"Cole os CNPJs aqui — um por linha ou separados por vírgula.\n\nExemplos:\n11.222.333/0001-44\n11222333000144, 55666777000188"}
            rows={7}
            disabled={rodando}
            className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-sm text-white placeholder-gray-600 font-mono focus:outline-none focus:border-blue-500 resize-none disabled:opacity-50"
          />

          <div className="flex items-center justify-between">
            <p className="text-xs text-gray-500">Máximo 50 CNPJs por lote · Inválidos são ignorados</p>
            <div className="flex gap-2">
              {itens.length > 0 && !rodando && (
                <button
                  onClick={() => { setItens([]); setTexto('') }}
                  className="px-4 py-2 text-sm text-gray-400 hover:text-white border border-gray-700 rounded-lg transition-colors"
                >
                  Limpar
                </button>
              )}
              <button
                onClick={iniciar}
                disabled={!cnpjs.length || rodando}
                className="px-5 py-2 text-sm font-medium bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed text-white rounded-lg transition-colors flex items-center gap-2"
              >
                {rodando ? (
                  <><svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" strokeDasharray="31.4" strokeDashoffset="15" /></svg>Importando...</>
                ) : (
                  <><svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" /></svg>
                  Importar {cnpjs.length > 0 ? `(${cnpjs.length})` : ''}</>
                )}
              </button>
            </div>
          </div>
        </div>

        {resumo && (
          <div className="grid grid-cols-4 gap-3">
            {[
              { label: 'Importados',  value: resumo.importado, color: 'text-green-400'  },
              { label: 'Já existiam', value: resumo.ja_existe, color: 'text-yellow-400' },
              { label: 'Erros',       value: resumo.erro,      color: 'text-red-400'    },
              { label: 'Pendentes',   value: resumo.pendente,  color: 'text-gray-400'   },
            ].map((s) => (
              <div key={s.label} className="bg-gray-900 border border-gray-800 rounded-lg p-3 text-center">
                <p className={`text-2xl font-bold ${s.color}`}>{s.value}</p>
                <p className="text-xs text-gray-500 mt-0.5">{s.label}</p>
              </div>
            ))}
          </div>
        )}

        {itens.length > 0 && (
          <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-800 text-xs text-gray-500 uppercase tracking-wider">
                  <th className="px-4 py-3 text-left">CNPJ</th>
                  <th className="px-4 py-3 text-left">Empresa</th>
                  <th className="px-4 py-3 text-left">Status</th>
                  <th className="px-4 py-3 text-right">Ação</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800">
                {itens.map((item) => (
                  <tr key={item.cnpj} className="hover:bg-gray-800/30 transition-colors">
                    <td className="px-4 py-3 font-mono text-xs text-gray-400">{fmtCNPJ(item.cnpj)}</td>
                    <td className="px-4 py-3">
                      {item.empresa ? (
                        <div>
                          <p className="text-white font-medium">{item.empresa.nome_fantasia || item.empresa.razao_social}</p>
                          {item.empresa.municipio && (
                            <p className="text-xs text-gray-500">{item.empresa.municipio} / {item.empresa.uf || item.empresa.estado}</p>
                          )}
                        </div>
                      ) : (
                        <span className="text-gray-600 text-xs">{item.status === 'erro' ? item.msg : '—'}</span>
                      )}
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={item.status} /></td>
                    <td className="px-4 py-3 text-right">
                      {item.empresa?.id && (
                        <button
                          onClick={() => navigate(`/empresa/${item.empresa.id}`)}
                          className="text-xs text-blue-400 hover:text-blue-300 font-medium"
                        >
                          Ver Dossiê →
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Layout>
  )
}
