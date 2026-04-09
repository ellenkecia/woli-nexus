const ESTADOS = [
  'AC','AL','AM','AP','BA','CE','DF','ES','GO','MA','MG','MS','MT',
  'PA','PB','PE','PI','PR','RJ','RN','RO','RR','RS','SC','SE','SP','TO',
]

const OPORTUNIDADE_IA = [
  { value: 'Alta',  label: 'IA: Alta oportunidade'  },
  { value: 'Média', label: 'IA: Média oportunidade' },
  { value: 'Baixa', label: 'IA: Baixa oportunidade' },
]

export default function FilterBar({ filtros, onChange }) {
  const set = (key, val) => onChange({ ...filtros, [key]: val || undefined, pagina: 1 })

  const temFiltro = filtros.estado || filtros.cnae || filtros.com_lms != null || filtros.oportunidade_ia

  return (
    <div className="flex flex-wrap gap-3 items-center">
      <select
        value={filtros.estado ?? ''}
        onChange={(e) => set('estado', e.target.value)}
        className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
      >
        <option value="">Todos os estados</option>
        {ESTADOS.map((uf) => (
          <option key={uf} value={uf}>{uf}</option>
        ))}
      </select>

      <input
        type="text"
        placeholder="CNAE (ex: 8599)"
        value={filtros.cnae ?? ''}
        onChange={(e) => set('cnae', e.target.value)}
        className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 w-44"
      />

      <select
        value={filtros.com_lms ?? ''}
        onChange={(e) => set('com_lms', e.target.value === '' ? undefined : e.target.value === 'true')}
        className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
      >
        <option value="">LMS: todos</option>
        <option value="true">Com LMS detectado</option>
        <option value="false">Sem LMS</option>
      </select>

      <select
        value={filtros.oportunidade_ia ?? ''}
        onChange={(e) => set('oportunidade_ia', e.target.value)}
        className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500"
      >
        <option value="">IA: todas</option>
        {OPORTUNIDADE_IA.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>

      {temFiltro && (
        <button
          onClick={() => onChange({ pagina: 1 })}
          className="text-xs text-gray-400 hover:text-white transition-colors underline"
        >
          Limpar filtros
        </button>
      )}
    </div>
  )
}
