const ESTILOS = {
  cliente_woli:       'bg-blue-500/15   text-blue-300   ring-blue-500/30',
  cliente_concorrente:'bg-yellow-500/15 text-yellow-300 ring-yellow-500/30',
  sem_lms:            'bg-green-500/15  text-green-300  ring-green-500/30',
  lms_outro:          'bg-purple-500/15 text-purple-300 ring-purple-500/30',
  interesse_ead:      'bg-orange-500/15 text-orange-300 ring-orange-500/30',
}

const ICONES = {
  cliente_woli:        '★',
  cliente_concorrente: '⚡',
  sem_lms:             '◎',
  lms_outro:           '?',
  interesse_ead:       '~',
}

export default function ClassificacaoBadge({ classificacao }) {
  if (!classificacao) return null
  const { classificacao: tipo, label, oportunidade } = classificacao
  const estilo = ESTILOS[tipo] ?? ESTILOS.lms_outro
  const icone  = ICONES[tipo]  ?? '•'

  return (
    <div className={`inline-flex flex-col gap-1 px-3 py-2 rounded-lg ring-1 ${estilo}`}>
      <div className="flex items-center gap-1.5">
        <span className="text-xs">{icone}</span>
        <span className="text-xs font-semibold">{label}</span>
      </div>
      <p className="text-xs opacity-70 leading-snug max-w-[220px]">{oportunidade}</p>
    </div>
  )
}
