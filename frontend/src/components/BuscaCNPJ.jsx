import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { buscarPorCNPJ } from '../services/empresas'

function formatarCNPJ(valor) {
  const nums = valor.replace(/\D/g, '').slice(0, 14)
  return nums
    .replace(/^(\d{2})(\d)/, '$1.$2')
    .replace(/^(\d{2})\.(\d{3})(\d)/, '$1.$2.$3')
    .replace(/\.(\d{3})(\d)/, '.$1/$2')
    .replace(/(\d{4})(\d)/, '$1-$2')
}

export default function BuscaCNPJ() {
  const [valor, setValor] = useState('')
  const navigate = useNavigate()

  const { mutate, isPending, error } = useMutation({
    mutationFn: () => buscarPorCNPJ(valor.replace(/\D/g, '')),
    onSuccess: (empresa) => navigate(`/empresa/${empresa.id}`),
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    const nums = valor.replace(/\D/g, '')
    if (nums.length === 14) mutate()
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-3">
      <div className="flex gap-3">
        <input
          type="text"
          value={valor}
          onChange={(e) => setValor(formatarCNPJ(e.target.value))}
          placeholder="00.000.000/0000-00"
          className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 text-lg tracking-widest"
          maxLength={18}
        />
        <button
          type="submit"
          disabled={valor.replace(/\D/g, '').length !== 14 || isPending}
          className="px-6 py-3 bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:text-gray-500 rounded-lg font-medium transition-colors whitespace-nowrap"
        >
          {isPending ? 'Buscando...' : 'Buscar'}
        </button>
      </div>
      {error && (
        <p className="text-red-400 text-sm">
          {error.response?.data?.detail ?? 'CNPJ não encontrado ou erro na consulta.'}
        </p>
      )}
    </form>
  )
}
