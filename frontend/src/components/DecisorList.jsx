import { useMutation, useQueryClient } from '@tanstack/react-query'
import { buscarDecisores } from '../services/empresas'
import Tooltip from './Tooltip'
import { useToast } from './Toast'

const TIPO_CONFIG = {
  decisor_rh: { label: 'RH / T&D / DHO', cor: 'text-blue-400',   bg: 'bg-blue-500/10 border-blue-500/20' },
  executivo:  { label: 'Executivos',      cor: 'text-purple-400', bg: 'bg-purple-500/10 border-purple-500/20' },
  outro:      { label: 'Outros',          cor: 'text-gray-400',   bg: 'bg-gray-800/50 border-gray-700/50' },
}

function formatarSeguidores(n) {
  if (!n) return null
  if (n >= 1000) return `${(n / 1000).toFixed(n >= 10000 ? 0 : 1)}K`
  return String(n)
}

function GrupoDecisor({ tipo, decisores }) {
  const cfg = TIPO_CONFIG[tipo] ?? TIPO_CONFIG.outro
  return (
    <div>
      <p className={`text-xs font-semibold uppercase tracking-wider mb-2 ${cfg.cor}`}>
        {cfg.label} ({decisores.length})
      </p>
      <div className="flex flex-col gap-2">
        {decisores.map((d, i) => (
          <div key={i} className={`flex items-center justify-between rounded-lg px-4 py-3 border ${cfg.bg}`}>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <p className="text-sm font-medium text-white truncate">{d.nome}</p>
                {d.seguidores && (
                  <Tooltip text={`${d.seguidores.toLocaleString('pt-BR')} seguidores no LinkedIn`}>
                    <span className="text-xs text-gray-500 shrink-0">
                      {formatarSeguidores(d.seguidores)} seg.
                    </span>
                  </Tooltip>
                )}
              </div>
              {d.cargo && <p className="text-xs text-gray-400 truncate">{d.cargo}</p>}
            </div>
            {d.linkedin_url && (
              <Tooltip text="Abrir perfil no LinkedIn">
                <a
                  href={d.linkedin_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-blue-400 hover:text-blue-300 transition-colors shrink-0 ml-4"
                >
                  LinkedIn ↗
                </a>
              </Tooltip>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export default function DecisorList({ empresaId, decisores = [], onLog }) {
  const queryClient = useQueryClient()
  const toast = useToast()

  const { mutate, isPending } = useMutation({
    mutationFn: () => buscarDecisores(empresaId),
    onMutate: () => {
      onLog?.('Busca de decisores no LinkedIn iniciada...', 'info')
      console.log(`[LinkedIn Mapper] empresaId=${empresaId} — iniciado`)
    },
    onSuccess: (result) => {
      queryClient.invalidateQueries({ queryKey: ['dossie', empresaId] })
      const total = result?.total_encontrados ?? 0
      onLog?.(`${total} perfil(is) encontrado(s) no LinkedIn.`, total > 0 ? 'success' : 'warning')
      toast({ type: total > 0 ? 'success' : 'warning', message: `${total} perfil(is) encontrado(s).` })
      console.log('[LinkedIn Mapper] resultado:', result)
    },
    onError: (err) => {
      const detail = err.response?.data?.detail ?? err.message ?? 'Erro desconhecido'
      onLog?.(`Erro na busca de decisores: ${detail}`, 'error')
      toast({ type: 'error', message: `Erro ao buscar decisores: ${detail}` })
      console.error('[LinkedIn Mapper] erro:', err)
    },
  })

  // Agrupa por tipo, mantendo ordem: decisor_rh → executivo → outro
  const grupos = ['decisor_rh', 'executivo', 'outro'].reduce((acc, tipo) => {
    const grupo = decisores.filter((d) => (d.tipo_perfil ?? 'outro') === tipo)
    if (grupo.length) acc.push({ tipo, decisores: grupo })
    return acc
  }, [])

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-base font-semibold text-gray-200">
          Decisores ({decisores.length})
        </h2>
        <Tooltip text="Busca perfis no LinkedIn — RH, executivos, fundadores e outros">
          <button
            onClick={() => mutate()}
            disabled={isPending}
            className="px-4 py-1.5 text-sm bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:text-gray-500 disabled:cursor-not-allowed rounded-lg font-medium transition-colors"
          >
            {isPending ? 'Buscando...' : decisores.length > 0 ? 'Atualizar' : 'Buscar no LinkedIn'}
          </button>
        </Tooltip>
      </div>

      {decisores.length === 0 ? (
        <p className="text-gray-500 text-sm py-4 text-center border border-dashed border-gray-800 rounded-lg">
          Nenhum perfil mapeado. Clique em "Buscar no LinkedIn" para iniciar.
        </p>
      ) : (
        <div className="flex flex-col gap-5">
          {grupos.map(({ tipo, decisores: grupo }) => (
            <GrupoDecisor key={tipo} tipo={tipo} decisores={grupo} />
          ))}
        </div>
      )}
    </div>
  )
}
