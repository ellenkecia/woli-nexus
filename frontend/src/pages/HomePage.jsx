import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import Layout from '../components/Layout'
import BuscaCNPJ from '../components/BuscaCNPJ'
import FilterBar from '../components/FilterBar'
import EmpresaCard from '../components/EmpresaCard'
import { listarEmpresas, getDashboard } from '../services/empresas'

function StatCard({ label, value, color, active, onClick }) {
  return (
    <button
      onClick={onClick}
      className={`text-left p-4 rounded-xl border transition-all ${
        active
          ? 'border-blue-500 bg-blue-500/10'
          : 'border-gray-800 bg-gray-900 hover:border-gray-700'
      }`}
    >
      <p className={`text-2xl font-bold ${color}`}>{value ?? '—'}</p>
      <p className="text-xs text-gray-500 mt-0.5">{label}</p>
    </button>
  )
}

export default function HomePage() {
  const [filtros, setFiltros] = useState({ pagina: 1, por_pagina: 20 })

  const { data: dash } = useQuery({
    queryKey: ['dashboard'],
    queryFn: getDashboard,
    staleTime: 30_000,
  })

  const { data, isLoading, isError } = useQuery({
    queryKey: ['empresas', filtros],
    queryFn: () => listarEmpresas(filtros),
    keepPreviousData: true,
  })

  const empresas = data?.empresas ?? []
  const total    = data?.total ?? 0

  function setFiltroOportunidade(valor) {
    const atual = filtros.oportunidade_ia
    setFiltros({ ...filtros, pagina: 1, oportunidade_ia: atual === valor ? undefined : valor })
  }

  return (
    <Layout>
      <div className="max-w-4xl mx-auto space-y-8">

        {/* Busca CNPJ */}
        <div>
          <h1 className="text-2xl font-bold text-white mb-1">Buscar Empresa</h1>
          <p className="text-gray-400 text-sm mb-5">Informe o CNPJ para consultar ou adicionar uma empresa.</p>
          <BuscaCNPJ />
        </div>

        {/* Dashboard */}
        {dash && (
          <div className="border-t border-gray-800 pt-6">
            <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">Resumo</h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
              <StatCard
                label="Total"
                value={dash.total}
                color="text-white"
                active={!filtros.oportunidade_ia && filtros.oportunidade_ia !== 'false'}
                onClick={() => setFiltros({ pagina: 1, por_pagina: 20 })}
              />
              <StatCard
                label="Alta oportunidade"
                value={dash.oportunidade_alta}
                color="text-green-400"
                active={filtros.oportunidade_ia === 'Alta'}
                onClick={() => setFiltroOportunidade('Alta')}
              />
              <StatCard
                label="Média oportunidade"
                value={dash.oportunidade_media}
                color="text-yellow-400"
                active={filtros.oportunidade_ia === 'Média'}
                onClick={() => setFiltroOportunidade('Média')}
              />
              <StatCard
                label="Baixa oportunidade"
                value={dash.oportunidade_baixa}
                color="text-red-400"
                active={filtros.oportunidade_ia === 'Baixa'}
                onClick={() => setFiltroOportunidade('Baixa')}
              />
              <StatCard
                label="Sem análise"
                value={dash.sem_analise}
                color="text-gray-400"
                active={false}
                onClick={() => {}}
              />
              <StatCard
                label="Com LMS"
                value={dash.com_lms}
                color="text-blue-400"
                active={filtros.com_lms === true}
                onClick={() => setFiltros(f => ({ ...f, pagina: 1, com_lms: f.com_lms === true ? undefined : true }))}
              />
            </div>
            {dash.score_medio != null && dash.oportunidade_alta + dash.oportunidade_media + dash.oportunidade_baixa > 0 && (
              <p className="text-xs text-gray-600 mt-2">
                Score médio IA: <span className="text-gray-400 font-medium">{Math.round(dash.score_medio)}/100</span>
              </p>
            )}
          </div>
        )}

        {/* Lista */}
        <div className="border-t border-gray-800 pt-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-gray-200">
              Empresas{total > 0 ? ` (${total})` : ''}
              {filtros.oportunidade_ia && (
                <span className="ml-2 text-sm font-normal text-gray-500">
                  · filtradas por oportunidade {filtros.oportunidade_ia}
                </span>
              )}
            </h2>
          </div>

          <FilterBar filtros={filtros} onChange={setFiltros} />

          <div className="mt-4 flex flex-col gap-3">
            {isLoading && (
              <p className="text-gray-500 text-sm text-center py-8">Carregando...</p>
            )}
            {isError && (
              <p className="text-red-400 text-sm text-center py-8">Erro ao carregar empresas.</p>
            )}
            {!isLoading && !isError && empresas.length === 0 && (
              <p className="text-gray-500 text-sm text-center py-8 border border-dashed border-gray-800 rounded-lg">
                Nenhuma empresa encontrada.
              </p>
            )}
            {empresas.map((emp) => (
              <EmpresaCard key={emp.id} empresa={emp} />
            ))}
          </div>

          {total > filtros.por_pagina && (
            <div className="flex justify-center gap-3 mt-6">
              <button
                disabled={filtros.pagina <= 1}
                onClick={() => setFiltros((f) => ({ ...f, pagina: f.pagina - 1 }))}
                className="px-4 py-2 text-sm bg-gray-800 hover:bg-gray-700 disabled:opacity-40 rounded-lg transition-colors"
              >
                Anterior
              </button>
              <span className="px-4 py-2 text-sm text-gray-400">
                Página {filtros.pagina}
              </span>
              <button
                disabled={filtros.pagina * filtros.por_pagina >= total}
                onClick={() => setFiltros((f) => ({ ...f, pagina: f.pagina + 1 }))}
                className="px-4 py-2 text-sm bg-gray-800 hover:bg-gray-700 disabled:opacity-40 rounded-lg transition-colors"
              >
                Próxima
              </button>
            </div>
          )}
        </div>

      </div>
    </Layout>
  )
}
