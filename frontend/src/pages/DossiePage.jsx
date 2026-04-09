import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import Layout from '../components/Layout'
import LMSBadge from '../components/LMSBadge'
import DecisorList from '../components/DecisorList'
import Tooltip from '../components/Tooltip'
import { useToast } from '../components/Toast'
import { getDossie, scanLMS, atualizarEmpresa, atualizarWebsite, buscarMencoesLMS, gerarAnaliseIA } from '../services/empresas'
import ClassificacaoBadge from '../components/ClassificacaoBadge'

function Campo({ label, valor }) {
  if (!valor) return null
  return (
    <div>
      <p className="text-xs text-gray-500 mb-0.5">{label}</p>
      <p className="text-sm text-white">{valor}</p>
    </div>
  )
}

function LogPanel({ entries }) {
  if (entries.length === 0) return null
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 mt-4">
      <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">Log de Atividades</h2>
      <div className="flex flex-col gap-1.5">
        {entries.map((e, i) => (
          <div key={i} className="flex items-start gap-3 text-xs">
            <span className="text-gray-600 shrink-0 tabular-nums">{e.time}</span>
            <span className={
              e.type === 'success' ? 'text-green-400' :
              e.type === 'error'   ? 'text-red-400'   :
              e.type === 'warning' ? 'text-yellow-400' :
              'text-gray-400'
            }>
              {e.message}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

function now() {
  return new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

export default function DossiePage() {
  const { id } = useParams()
  const empresaId = Number(id)
  const queryClient = useQueryClient()
  const toast = useToast()
  const [log, setLog] = useState([])

  const addLog = (message, type = 'info') =>
    setLog((prev) => [...prev, { time: now(), message, type }])

  const { data, isLoading, isError } = useQuery({
    queryKey: ['dossie', empresaId],
    queryFn: () => getDossie(empresaId),
  })

  const [editandoWebsite, setEditandoWebsite] = useState(false)
  const [websiteInput, setWebsiteInput] = useState('')

  const { mutate: atualizarDados, isPending: atualizandoDados } = useMutation({
    mutationFn: () => atualizarEmpresa(data?.empresa?.cnpj?.replace(/\D/g, '')),
    onMutate: () => addLog('Re-buscando dados na Receita Federal + website finder...', 'info'),
    onSuccess: (emp) => {
      queryClient.invalidateQueries({ queryKey: ['dossie', empresaId] })
      const msg = emp?.website ? `Dados atualizados. Website encontrado: ${emp.website}` : 'Dados atualizados. Website não encontrado automaticamente.'
      addLog(msg, emp?.website ? 'success' : 'warning')
      toast({ type: emp?.website ? 'success' : 'warning', message: msg })
    },
    onError: (err) => {
      const detail = err.response?.data?.detail ?? err.message
      addLog(`Erro ao atualizar: ${detail}`, 'error')
      toast({ type: 'error', message: `Erro ao atualizar: ${detail}` })
    },
  })

  const { mutate: salvarWebsite, isPending: salvandoWebsite } = useMutation({
    mutationFn: () => atualizarWebsite(empresaId, websiteInput.trim()),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dossie', empresaId] })
      addLog(`Website atualizado manualmente: ${websiteInput.trim()}`, 'success')
      toast({ type: 'success', message: 'Website salvo com sucesso.' })
      setEditandoWebsite(false)
    },
    onError: (err) => {
      toast({ type: 'error', message: err.response?.data?.detail ?? 'Erro ao salvar website.' })
    },
  })

  const [mencoesVisiveis, setMencoesVisiveis] = useState(false)

  const {
    mutate: buscarMencoes,
    isPending: buscandoMencoes,
    data: mencoes,
  } = useMutation({
    mutationFn: () => buscarMencoesLMS(empresaId),
    onMutate: () => addLog('Buscando menções de LMS/EAD na web...', 'info'),
    onSuccess: (result) => {
      setMencoesVisiveis(true)
      addLog(`${result.total} menção(ões) encontrada(s) na web.`, result.total > 0 ? 'success' : 'warning')
      toast({ type: result.total > 0 ? 'success' : 'warning', message: `${result.total} resultado(s) encontrado(s).` })
    },
    onError: (err) => {
      const detail = err.response?.data?.detail ?? err.message
      addLog(`Erro na busca de menções: ${detail}`, 'error')
      toast({ type: 'error', message: `Erro: ${detail}` })
    },
  })

  const {
    mutate: gerarAnalise,
    isPending: gerandoAnalise,
    data: analiseIA,
  } = useMutation({
    mutationFn: () => gerarAnaliseIA(empresaId),
    onMutate: () => addLog('Gerando análise IA...', 'info'),
    onSuccess: (result) => {
      const score = result.analise?.score ?? '?'
      const op = result.analise?.oportunidade_woli ?? '?'
      addLog(`Análise IA concluída — Score ${score}/100 — Oportunidade: ${op}`, 'success')
      toast({ type: 'success', message: `Análise gerada — Score ${score}/100` })
    },
    onError: (err) => {
      const detail = err.response?.data?.detail ?? err.message
      addLog(`Erro na análise IA: ${detail}`, 'error')
      toast({ type: 'error', message: `Erro: ${detail}` })
    },
  })

  const { mutate: executarScan, isPending: scanPending, data: scanResult, reset: resetScan } = useMutation({
    mutationFn: () => scanLMS(empresaId),
    onMutate: () => {
      addLog('LMS Scan iniciado...', 'info')
      console.log(`[LMS Scan] empresaId=${empresaId} — iniciado`)
    },
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ['dossie', empresaId] })
      if (result.status === 'detectado') {
        addLog(`LMS detectado: ${result.lms_detectado} (confiança ${result.confianca}%) — Nível ${result.nivel_deteccao}`, 'success')
        toast({ type: 'success', message: `LMS detectado: ${result.lms_detectado} (${result.confianca}%)` })
        console.log('[LMS Scan] resultado:', result)
      } else if (result.status === 'sem_website') {
        addLog('Scan cancelado: empresa sem website cadastrado.', 'warning')
        toast({ type: 'warning', message: 'Empresa sem website cadastrado.' })
        console.warn('[LMS Scan] sem website')
      } else {
        addLog(`Nenhum LMS detectado em ${result.website}`, 'warning')
        toast({ type: 'warning', message: 'Nenhum LMS detectado no site.' })
        console.log('[LMS Scan] nenhum LMS:', result)
      }
    },
    onError: (err) => {
      const detail = err.response?.data?.detail ?? err.message ?? 'Erro desconhecido'
      addLog(`Erro no scan: ${detail}`, 'error')
      toast({ type: 'error', message: `Erro no scan: ${detail}` })
      console.error('[LMS Scan] erro:', err)
    },
  })

  if (isLoading) {
    return (
      <Layout>
        <p className="text-gray-500 text-center py-20">Carregando dossiê...</p>
      </Layout>
    )
  }

  if (isError || !data) {
    return (
      <Layout>
        <p className="text-red-400 text-center py-20">Empresa não encontrada.</p>
      </Layout>
    )
  }

  const { empresa, lms: lmsHistorico, decisores, analise_ia: analiseIaSalva } = data
  const lms = Array.isArray(lmsHistorico) ? lmsHistorico[0] : lmsHistorico

  // Normaliza análise: aceita formato do banco (oportunidade + arrays como JSON string)
  // ou formato direto da mutation (oportunidade_woli + arrays reais)
  function normalizeAnalise(a) {
    if (!a) return null
    const parseArr = (v) => {
      if (Array.isArray(v)) return v
      if (typeof v === 'string' && v.startsWith('[')) { try { return JSON.parse(v) } catch { return [] } }
      return []
    }
    return {
      ...a,
      oportunidade_woli: a.oportunidade_woli || a.oportunidade,
      servicos_recomendados: parseArr(a.servicos_recomendados),
      pontos_positivos:      parseArr(a.pontos_positivos),
      pontos_atencao:        parseArr(a.pontos_atencao),
      proximos_passos:       parseArr(a.proximos_passos),
      decisores_chave:       parseArr(a.decisores_chave),
      model: a.model || a.model_ia,
    }
  }

  // Mutation result tem prioridade; fallback para análise salva no banco
  const analiseExibir = normalizeAnalise(analiseIA?.analise ?? analiseIaSalva)

  const enderecoCompleto = [
    empresa.logradouro,
    empresa.numero,
    empresa.complemento,
    empresa.bairro,
    empresa.cidade,
    empresa.estado,
  ].filter(Boolean).join(', ')

  return (
    <Layout>
      <div className="max-w-3xl mx-auto">
        <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-gray-400 hover:text-white transition-colors mb-6">
          ← Voltar
        </Link>

        {/* Cabeçalho da empresa */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-4">
          <div className="flex items-start justify-between gap-4 mb-5">
            <div>
              <h1 className="text-xl font-bold text-white">
                {empresa.nome_fantasia || empresa.razao_social}
              </h1>
              {empresa.nome_fantasia && (
                <p className="text-sm text-gray-400 mt-0.5">{empresa.razao_social}</p>
              )}
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <LMSBadge lms={lms?.lms_detectado} confianca={lms?.confianca} />
              <Tooltip text="Re-busca dados na Receita Federal e tenta encontrar o website automaticamente">
                <button
                  onClick={() => atualizarDados()}
                  disabled={atualizandoDados}
                  className="px-3 py-1.5 text-xs bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 disabled:text-gray-600 disabled:cursor-not-allowed rounded-lg font-medium transition-colors"
                >
                  {atualizandoDados ? 'Atualizando...' : 'Atualizar dados'}
                </button>
              </Tooltip>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-x-8 gap-y-4">
            <Campo label="CNPJ" valor={empresa.cnpj} />
            <Campo label="CNAE" valor={empresa.cnae_principal ? `${empresa.cnae_principal}${empresa.cnae_descricao ? ` — ${empresa.cnae_descricao}` : ''}` : null} />
            <Campo label="Endereço" valor={enderecoCompleto || null} />
            <Campo label="CEP" valor={empresa.cep} />
            <Campo label="Telefone" valor={empresa.telefone} />

            {/* Website — editável */}
            <div>
              <div className="flex items-center gap-2 mb-0.5">
                <p className="text-xs text-gray-500">Website</p>
                {!editandoWebsite && (
                  <button
                    onClick={() => { setWebsiteInput(empresa.website ?? ''); setEditandoWebsite(true) }}
                    className="text-xs text-gray-600 hover:text-gray-400 transition-colors"
                  >
                    {empresa.website ? 'editar' : '+ informar'}
                  </button>
                )}
              </div>
              {editandoWebsite ? (
                <div className="flex gap-2 items-center">
                  <input
                    type="text"
                    value={websiteInput}
                    onChange={(e) => setWebsiteInput(e.target.value)}
                    placeholder="https://www.empresa.com.br"
                    className="flex-1 bg-gray-800 border border-gray-600 rounded px-2 py-1 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-blue-500"
                    onKeyDown={(e) => e.key === 'Enter' && salvarWebsite()}
                    autoFocus
                  />
                  <button
                    onClick={() => salvarWebsite()}
                    disabled={!websiteInput.trim() || salvandoWebsite}
                    className="px-3 py-1 text-xs bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:text-gray-500 rounded font-medium transition-colors"
                  >
                    Salvar
                  </button>
                  <button
                    onClick={() => setEditandoWebsite(false)}
                    className="px-2 py-1 text-xs text-gray-500 hover:text-gray-300 transition-colors"
                  >
                    Cancelar
                  </button>
                </div>
              ) : empresa.website ? (
                <a
                  href={empresa.website.startsWith('http') ? empresa.website : `https://${empresa.website}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-sm text-blue-400 hover:text-blue-300 transition-colors"
                >
                  {empresa.website}
                </a>
              ) : (
                <p className="text-sm text-gray-600 italic">Não informado</p>
              )}
            </div>
          </div>
        </div>

        {/* LMS Detection */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-4">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-gray-200">LMS Detection</h2>
            <Tooltip text={empresa.website ? 'Analisa subdomínios e estrutura do site em busca de LMS' : 'Empresa sem website — não é possível escanear'}>
              <button
                onClick={() => { resetScan(); executarScan() }}
                disabled={scanPending || !empresa.website}
                className="px-4 py-1.5 text-sm bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 disabled:text-gray-600 disabled:cursor-not-allowed rounded-lg font-medium transition-colors"
              >
                {scanPending ? 'Escaneando...' : lms?.lms_detectado ? 'Re-escanear' : 'Escanear'}
              </button>
            </Tooltip>
          </div>

          {scanPending && (
            <p className="text-blue-400 text-sm mb-3 animate-pulse">
              Analisando subdomínios e estrutura do site... pode levar até 30 segundos.
            </p>
          )}

          {scanResult?.status === 'nao_detectado' && !scanPending && (
            <p className="text-gray-400 text-sm mb-3">
              Nenhum LMS detectado em <span className="text-gray-300">{scanResult.website}</span>.
            </p>
          )}

          {lms?.lms_detectado ? (
            <div className="flex flex-col gap-4">
              <div className="flex flex-wrap items-start gap-3">
                <LMSBadge lms={lms.lms_detectado} confianca={lms.confianca} />
                <span className="text-xs text-gray-500 mt-1">Nível {lms.nivel_deteccao}</span>
              </div>
              <ClassificacaoBadge classificacao={lms.classificacao_comercial ?? scanResult?.classificacao_comercial} />
              {lms.url_detectada && (
                <div>
                  <p className="text-xs text-gray-500 mb-0.5">URL detectada</p>
                  <p className="text-xs text-gray-300 break-all">{lms.url_detectada}</p>
                </div>
              )}
              {lms.data_scan && (
                <p className="text-xs text-gray-600">
                  Último scan: {new Date(lms.data_scan).toLocaleString('pt-BR')}
                </p>
              )}
            </div>
          ) : (
            <>
              {scanResult?.classificacao_comercial && (
                <div className="mb-3">
                  <ClassificacaoBadge classificacao={scanResult.classificacao_comercial} />
                </div>
              )}
              {!scanResult && (
                <p className="text-gray-500 text-sm py-2">
                  {empresa.website
                    ? 'Nenhum LMS detectado ainda. Clique em "Escanear" para verificar.'
                    : 'Empresa sem website. O scan tentará encontrar portal em plataformas conhecidas.'}
                </p>
              )}
            </>
          )}
        </div>

        {/* Menções na Web */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-4">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-gray-200">Menções na Web</h2>
              <p className="text-xs text-gray-500 mt-0.5">Notícias, redes sociais, portais e menções de LMS</p>
            </div>
            <Tooltip text="Busca notícias em portais jornalísticos, Instagram, LinkedIn e menções de LMS/EAD">
              <button
                onClick={() => buscarMencoes()}
                disabled={buscandoMencoes}
                className="px-4 py-1.5 text-sm bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 disabled:text-gray-600 disabled:cursor-not-allowed rounded-lg font-medium transition-colors"
              >
                {buscandoMencoes ? 'Buscando...' : mencoes ? 'Atualizar' : 'Buscar'}
              </button>
            </Tooltip>
          </div>

          {buscandoMencoes && (
            <p className="text-blue-400 text-sm animate-pulse">
              Pesquisando notícias, Instagram, LinkedIn e menções de LMS para "{empresa.nome_fantasia || empresa.razao_social}"...
            </p>
          )}

          {mencoes && mencoesVisiveis && (
            mencoes.total === 0 ? (
              <p className="text-gray-500 text-sm py-2">Nenhuma menção encontrada nas fontes pesquisadas.</p>
            ) : (
              <div className="flex flex-col gap-6">
                {(() => {
                  // Ordem preferida de exibição dos grupos
                  const ORDEM_GRUPOS = ['Notícias', 'Instagram', 'LinkedIn', 'LMS / Plataforma', 'Mídia / Prêmios', 'Outros']
                  const GRUPO_META = {
                    'Notícias':        { icon: '📰', color: 'text-emerald-400' },
                    'Instagram':       { icon: '📸', color: 'text-pink-400' },
                    'LinkedIn':        { icon: '💼', color: 'text-blue-400' },
                    'LMS / Plataforma':{ icon: '🎓', color: 'text-purple-400' },
                    'Mídia / Prêmios': { icon: '🏆', color: 'text-yellow-400' },
                  }

                  const grupos = {}
                  mencoes.resultados.forEach((r) => {
                    const g = r.grupo || 'Outros'
                    if (!grupos[g]) grupos[g] = []
                    grupos[g].push(r)
                  })

                  const gruposOrdenados = [
                    ...ORDEM_GRUPOS.filter(g => grupos[g]),
                    ...Object.keys(grupos).filter(g => !ORDEM_GRUPOS.includes(g)),
                  ]

                  return gruposOrdenados.map((grupo) => {
                    const itens = grupos[grupo]
                    const meta = GRUPO_META[grupo] || { icon: '🔗', color: 'text-gray-400' }
                    return (
                      <div key={grupo}>
                        <p className={`text-xs font-semibold uppercase tracking-wider mb-2 flex items-center gap-1.5 ${meta.color}`}>
                          <span>{meta.icon}</span>{grupo} <span className="text-gray-600 font-normal normal-case tracking-normal">({itens.length})</span>
                        </p>
                        <div className="flex flex-col gap-2">
                          {itens.map((r, i) => (
                            <a
                              key={i}
                              href={r.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="block bg-gray-800/50 hover:bg-gray-800 rounded-lg px-4 py-3 transition-colors group"
                            >
                              <div className="flex items-start justify-between gap-3">
                                <p className="text-sm font-medium text-blue-400 group-hover:text-blue-300 line-clamp-1">
                                  {r.titulo || r.url}
                                </p>
                                <div className="flex items-center gap-1.5 shrink-0">
                                  {r.data && (
                                    <span className="text-xs text-gray-500">{r.data}</span>
                                  )}
                                  <span className="text-xs px-1.5 py-0.5 rounded bg-gray-700/50 text-gray-500">{r.fonte}</span>
                                </div>
                              </div>
                              {r.snippet && (
                                <p className="text-xs text-gray-400 mt-1 line-clamp-2">{r.snippet}</p>
                              )}
                              <p className="text-xs text-gray-600 mt-1 truncate">{r.url}</p>
                            </a>
                          ))}
                        </div>
                      </div>
                    )
                  })
                })()}
              </div>
            )
          )}

          {!mencoes && !buscandoMencoes && (
            <p className="text-gray-500 text-sm py-2">
              Clique em "Buscar" para encontrar notícias, posts no Instagram e menções na web.
            </p>
          )}
        </div>

        {/* Decisores */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <DecisorList empresaId={empresaId} decisores={decisores ?? []} onLog={addLog} />
        </div>

        {/* Análise IA */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 mb-4">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-gray-200 flex items-center gap-2">
                <span>✨</span> Análise IA
              </h2>
              <p className="text-xs text-gray-500 mt-0.5">Parecer comercial gerado por IA com base nos dados coletados</p>
            </div>
            <Tooltip text="Usa IA para analisar o potencial desta empresa como cliente Woli">
              <button
                onClick={() => gerarAnalise()}
                disabled={gerandoAnalise}
                className="px-4 py-1.5 text-sm bg-violet-700 hover:bg-violet-600 disabled:bg-gray-800 disabled:text-gray-600 disabled:cursor-not-allowed rounded-lg font-medium transition-colors"
              >
                {gerandoAnalise ? 'Analisando...' : analiseExibir ? 'Regerar' : 'Analisar'}
              </button>
            </Tooltip>
          </div>

          {gerandoAnalise && (
            <p className="text-violet-400 text-sm animate-pulse">
              Analisando os dados da empresa...
            </p>
          )}

          {analiseExibir && !gerandoAnalise && (() => {
            const a = analiseExibir
            const corOportunidade = {
              'Alta':  'text-emerald-400 bg-emerald-400/10 border-emerald-400/20',
              'Média': 'text-yellow-400 bg-yellow-400/10 border-yellow-400/20',
              'Baixa': 'text-red-400 bg-red-400/10 border-red-400/20',
            }[a.oportunidade_woli] ?? 'text-gray-400 bg-gray-700/20 border-gray-600/20'

            const corScore = a.score >= 70 ? 'bg-emerald-500' : a.score >= 40 ? 'bg-yellow-500' : 'bg-red-500'

            return (
              <div className="flex flex-col gap-5">
                {/* Header: score + oportunidade + ramo */}
                <div className="flex flex-wrap items-center gap-3">
                  <div className="flex items-center gap-2">
                    <div className="relative w-12 h-12">
                      <svg className="w-12 h-12 -rotate-90" viewBox="0 0 36 36">
                        <circle cx="18" cy="18" r="15.9" fill="none" stroke="#374151" strokeWidth="3" />
                        <circle cx="18" cy="18" r="15.9" fill="none" strokeWidth="3"
                          className={a.score >= 70 ? 'stroke-emerald-500' : a.score >= 40 ? 'stroke-yellow-500' : 'stroke-red-500'}
                          strokeDasharray={`${a.score} 100`} strokeLinecap="round"
                        />
                      </svg>
                      <span className="absolute inset-0 flex items-center justify-center text-xs font-bold text-white">{a.score}</span>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">Score</p>
                      <p className="text-sm font-semibold text-white">/100</p>
                    </div>
                  </div>
                  <div className="flex flex-col gap-1">
                    <span className={`text-sm font-semibold px-3 py-1.5 rounded-lg border ${corOportunidade}`}>
                      {a.oportunidade_woli} oportunidade
                    </span>
                    {a.tipo_oportunidade && (
                      <span className="text-xs text-center text-gray-400 px-2 py-0.5 rounded bg-gray-800">
                        {a.tipo_oportunidade}
                      </span>
                    )}
                  </div>
                  <span className="text-sm text-gray-400 px-3 py-1.5 rounded-lg bg-gray-800 border border-gray-700">
                    {a.ramo}
                  </span>
                  <span className="text-xs text-gray-500 px-2 py-1 rounded bg-gray-800">
                    {a.porte_estimado}
                  </span>
                </div>

                {/* Resumo */}
                <div>
                  <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">Resumo</p>
                  <p className="text-sm text-gray-300 leading-relaxed">{a.resumo}</p>
                </div>

                {/* Justificativa */}
                <div>
                  <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">Análise Comercial</p>
                  <p className="text-sm text-gray-300 leading-relaxed">{a.justificativa}</p>
                </div>

                {/* Serviços recomendados */}
                {a.servicos_recomendados?.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Serviços Woli Recomendados</p>
                    <div className="flex flex-wrap gap-2">
                      {a.servicos_recomendados.map((s, i) => (
                        <span key={i} className="text-xs font-medium px-3 py-1.5 rounded-full bg-violet-500/10 border border-violet-500/25 text-violet-300">
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Pontos positivos e de atenção */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {a.pontos_positivos?.length > 0 && (
                    <div className="bg-emerald-400/5 border border-emerald-400/15 rounded-lg p-4">
                      <p className="text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-2">Pontos Positivos</p>
                      <ul className="flex flex-col gap-1">
                        {a.pontos_positivos.map((p, i) => (
                          <li key={i} className="text-xs text-gray-300 flex items-start gap-1.5">
                            <span className="text-emerald-500 mt-0.5 shrink-0">✓</span>{p}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {a.pontos_atencao?.length > 0 && (
                    <div className="bg-yellow-400/5 border border-yellow-400/15 rounded-lg p-4">
                      <p className="text-xs font-semibold text-yellow-400 uppercase tracking-wider mb-2">Pontos de Atenção</p>
                      <ul className="flex flex-col gap-1">
                        {a.pontos_atencao.map((p, i) => (
                          <li key={i} className="text-xs text-gray-300 flex items-start gap-1.5">
                            <span className="text-yellow-500 mt-0.5 shrink-0">⚠</span>{p}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>

                {/* Próximos passos */}
                {a.proximos_passos?.length > 0 && (
                  <div className="bg-blue-400/5 border border-blue-400/15 rounded-lg p-4">
                    <p className="text-xs font-semibold text-blue-400 uppercase tracking-wider mb-2">Próximos Passos</p>
                    <ol className="flex flex-col gap-1.5">
                      {a.proximos_passos.map((p, i) => (
                        <li key={i} className="text-xs text-gray-300 flex items-start gap-2">
                          <span className="text-blue-400 font-bold shrink-0">{i + 1}.</span>{p}
                        </li>
                      ))}
                    </ol>
                  </div>
                )}

                {/* Decisores-chave */}
                {a.decisores_chave?.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">Decisores-chave Identificados</p>
                    <div className="flex flex-wrap gap-2">
                      {a.decisores_chave.map((d, i) => (
                        <span key={i} className="text-xs text-gray-300 px-2.5 py-1 rounded-full bg-gray-800 border border-gray-700">{d}</span>
                      ))}
                    </div>
                  </div>
                )}

                <p className="text-xs text-gray-600 mt-1">Gerado por {a.model} · {a.tokens_usados} tokens</p>
              </div>
            )
          })()}

          {!analiseExibir && !gerandoAnalise && (
            <p className="text-gray-500 text-sm py-2">
              Clique em "Analisar" para gerar um parecer comercial com IA sobre esta empresa.
            </p>
          )}
        </div>

        {/* Log de atividades */}
        <LogPanel entries={log} />
      </div>
    </Layout>
  )
}
