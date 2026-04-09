import { useState, useEffect } from 'react'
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

function Toggle({ value, onChange, label, desc }) {
  return (
    <div className="flex items-start justify-between gap-4 py-3 border-b border-gray-800 last:border-0">
      <div>
        <p className="text-sm text-white font-medium">{label}</p>
        {desc && <p className="text-xs text-gray-500 mt-0.5">{desc}</p>}
      </div>
      <button
        onClick={() => onChange(!value)}
        className={`relative flex-shrink-0 w-10 h-6 rounded-full transition-colors ${value ? 'bg-blue-600' : 'bg-gray-700'}`}
      >
        <span className={`absolute top-1 w-4 h-4 bg-white rounded-full shadow transition-transform ${value ? 'translate-x-5' : 'translate-x-1'}`} />
      </button>
    </div>
  )
}

export default function ConfigPage() {
  const toast = useToast()
  const qc = useQueryClient()
  const [config, setConfig] = useState(null)

  const { data: configData, isLoading } = useQuery({
    queryKey: ['auto-config'],
    queryFn: svc.getConfig,
  })

  useEffect(() => {
    if (configData) setConfig(prev => prev ?? configData)
  }, [configData])

  const saveMut = useMutation({
    mutationFn: svc.saveConfig,
    onSuccess: () => {
      toast({ type: 'success', message: 'Configurações salvas!' })
      qc.invalidateQueries(['auto-config'])
    },
    onError: (e) => toast({ type: 'error', message: errMsg(e) }),
  })

  function handleSave() {
    if (!config) return
    saveMut.mutate({
      ativo:                   !!config.ativo,
      max_empresas_por_filtro: config.max_empresas_por_filtro ?? 20,
      enriquecer_lms:          !!config.enriquecer_lms,
      enriquecer_decisores:    !!config.enriquecer_decisores,
      enriquecer_mencoes:      !!config.enriquecer_mencoes,
      analisar_ia:             !!config.analisar_ia,
      score_minimo_ia:         config.score_minimo_ia ?? 50,
      expandir_cnae_clientes:  !!config.expandir_cnae_clientes,
    })
  }

  if (isLoading || !config) return (
    <Layout><p className="text-gray-400 text-sm">Carregando configurações...</p></Layout>
  )

  return (
    <Layout>
      <div className="max-w-2xl mx-auto space-y-6">

        <div>
          <h1 className="text-2xl font-bold text-white">Configurações</h1>
          <p className="text-sm text-gray-400 mt-0.5">Controles globais de enriquecimento e automação</p>
        </div>

        {/* Enriquecimento — aplica-se a TODAS as importações */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-white">Enriquecimento</h2>
            <p className="text-sm text-gray-500 mt-0.5">
              Executado automaticamente em <strong className="text-gray-300">toda empresa importada</strong> — manual por CNPJ ou pela prospecção automática.
            </p>
          </div>

          <Toggle
            value={config.enriquecer_lms}
            onChange={v => setConfig({ ...config, enriquecer_lms: v })}
            label="Detectar LMS"
            desc="Escaneia o site da empresa em busca de plataforma EAD"
          />
          <Toggle
            value={config.enriquecer_decisores}
            onChange={v => setConfig({ ...config, enriquecer_decisores: v })}
            label="Buscar decisores"
            desc="Mapeia perfis LinkedIn: RH, T&D, DHO, C-Level"
          />
          <Toggle
            value={config.analisar_ia}
            onChange={v => setConfig({ ...config, analisar_ia: v })}
            label="Análise IA"
            desc="Gera score e parecer comercial com IA"
          />

          {config.analisar_ia && (
            <div className="mt-5 pt-3 border-t border-gray-800">
              <label className="text-xs text-gray-400 block mb-1">
                Alertar abaixo de <span className="text-white font-medium">{config.score_minimo_ia}</span> pontos
              </label>
              <input
                type="range" min={0} max={100} value={config.score_minimo_ia}
                onChange={e => setConfig({ ...config, score_minimo_ia: parseInt(e.target.value) })}
                className="w-full accent-blue-500"
              />
              <div className="flex justify-between text-xs text-gray-600 mt-0.5">
                <span>0</span>
                <span>Empresas abaixo ficam sinalizadas para revisão — não são descartadas</span>
                <span>100</span>
              </div>
            </div>
          )}
        </div>

        {/* Automação — exclusivo da prospecção automática */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <div className="mb-4">
            <h2 className="text-base font-semibold text-white">Prospecção Automática</h2>
            <p className="text-sm text-gray-500 mt-0.5">
              Controla o comportamento da busca automática via GPT.
            </p>
          </div>

          <Toggle
            value={config.ativo}
            onChange={v => setConfig({ ...config, ativo: v })}
            label="Busca automática ativa"
            desc="Permite execução pelo agendador"
          />
          <Toggle
            value={config.expandir_cnae_clientes}
            onChange={v => setConfig({ ...config, expandir_cnae_clientes: v })}
            label="Expansão inteligente"
            desc="Inclui CNAEs dos clientes Woli como filtros extras"
          />

          <div className="mt-5 pt-3 border-t border-gray-800">
            <label className="text-xs text-gray-400 block mb-1">Empresas sugeridas por filtro (GPT)</label>
            <input
              type="number" min={5} max={50}
              value={config.max_empresas_por_filtro}
              onChange={e => setConfig({ ...config, max_empresas_por_filtro: parseInt(e.target.value) || 10 })}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
            />
            <p className="text-xs text-gray-600 mt-1">O GPT sugere até este número de empresas por filtro de busca</p>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            onClick={handleSave}
            disabled={saveMut.isPending}
            className="px-6 py-2.5 text-sm font-medium bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded-lg transition-colors"
          >
            {saveMut.isPending ? 'Salvando...' : 'Salvar Configurações'}
          </button>
        </div>

      </div>
    </Layout>
  )
}
