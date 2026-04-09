const COLORS = {
  Moodle:         'bg-orange-500/15 text-orange-400 ring-orange-500/30',
  Totvs:          'bg-blue-500/15 text-blue-400 ring-blue-500/30',
  SuccessFactors: 'bg-green-500/15 text-green-400 ring-green-500/30',
  Cornerstone:    'bg-purple-500/15 text-purple-400 ring-purple-500/30',
  TalentLMS:      'bg-yellow-500/15 text-yellow-400 ring-yellow-500/30',
  Docebo:         'bg-cyan-500/15 text-cyan-400 ring-cyan-500/30',
  Saber:          'bg-pink-500/15 text-pink-400 ring-pink-500/30',
}

export default function LMSBadge({ lms, confianca }) {
  if (!lms) return null
  const color = COLORS[lms] ?? 'bg-gray-500/15 text-gray-400 ring-gray-500/30'
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ring-1 ${color}`}>
      {lms}
      {confianca != null && (
        <span className="opacity-60">{Math.round(confianca)}%</span>
      )}
    </span>
  )
}
