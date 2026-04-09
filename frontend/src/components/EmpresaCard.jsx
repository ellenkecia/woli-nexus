import { Link } from 'react-router-dom'
import LMSBadge from './LMSBadge'

const CLASSIF_CORES = {
  cliente_woli:        'text-blue-400',
  cliente_concorrente: 'text-yellow-400',
  sem_lms:             'text-green-400',
  lms_outro:           'text-purple-400',
}

const CLASSIF_LABELS = {
  cliente_woli:        '★ Cliente Woli',
  cliente_concorrente: '⚡ Concorrente',
  sem_lms:             '◎ Sem LMS',
  lms_outro:           '• Outro LMS',
}

const IA_BADGE = {
  'Alta':  { cls: 'bg-green-900/60 border-green-700 text-green-300',  label: 'Alta'  },
  'Média': { cls: 'bg-yellow-900/60 border-yellow-700 text-yellow-300', label: 'Média' },
  'Baixa': { cls: 'bg-red-900/60 border-red-700 text-red-300',        label: 'Baixa' },
}

export default function EmpresaCard({ empresa }) {
  const { id, razao_social, nome_fantasia, cnpj, cidade, estado, cnae_descricao,
          lms_detectado, lms_confianca, classificacao_comercial,
          ia_oportunidade, ia_score } = empresa

  const iaBadge = ia_oportunidade ? IA_BADGE[ia_oportunidade] : null

  return (
    <Link
      to={`/empresa/${id}`}
      className="block bg-gray-900 border border-gray-800 rounded-xl p-5 hover:border-gray-600 hover:bg-gray-800/50 transition-all"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="font-semibold text-white truncate">
            {nome_fantasia || razao_social}
          </p>
          {nome_fantasia && (
            <p className="text-xs text-gray-500 truncate">{razao_social}</p>
          )}
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {iaBadge && (
            <span className={`text-xs font-medium px-2 py-0.5 rounded-full border ${iaBadge.cls}`}
              title={`Score IA: ${ia_score}`}>
              {iaBadge.label} {ia_score != null ? `· ${ia_score}` : ''}
            </span>
          )}
          {classificacao_comercial && (
            <span className={`text-xs font-medium ${CLASSIF_CORES[classificacao_comercial] ?? 'text-gray-400'}`}>
              {CLASSIF_LABELS[classificacao_comercial] ?? classificacao_comercial}
            </span>
          )}
          <LMSBadge lms={lms_detectado} confianca={lms_confianca} />
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-400">
        <span>{cnpj}</span>
        {cidade && <span>{cidade}{estado ? ` — ${estado}` : ''}</span>}
        {cnae_descricao && <span className="truncate max-w-[240px]">{cnae_descricao}</span>}
      </div>
    </Link>
  )
}
