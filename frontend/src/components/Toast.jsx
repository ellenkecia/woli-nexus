import { createContext, useContext, useState, useCallback } from 'react'

const ToastContext = createContext(null)

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const addToast = useCallback(({ type = 'info', message, duration = 4000 }) => {
    // Garante que message seja sempre string
    let msg = message
    if (Array.isArray(msg))         msg = msg.map(d => d?.msg || JSON.stringify(d)).join(' | ')
    else if (typeof msg === 'object' && msg !== null) msg = JSON.stringify(msg)
    else if (!msg)                  msg = 'Erro desconhecido'
    const id = Date.now()
    setToasts((prev) => [...prev, { id, type, message: String(msg) }])
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), duration)
  }, [])

  const remove = (id) => setToasts((prev) => prev.filter((t) => t.id !== id))

  return (
    <ToastContext.Provider value={addToast}>
      {children}
      <div className="fixed bottom-5 right-5 flex flex-col gap-2 z-50 max-w-sm w-full">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`flex items-start justify-between gap-3 px-4 py-3 rounded-lg shadow-lg text-sm font-medium border transition-all
              ${t.type === 'success' ? 'bg-green-900/90 border-green-700 text-green-200' : ''}
              ${t.type === 'error'   ? 'bg-red-900/90   border-red-700   text-red-200'   : ''}
              ${t.type === 'warning' ? 'bg-yellow-900/90 border-yellow-700 text-yellow-200' : ''}
              ${t.type === 'info'    ? 'bg-gray-800/90  border-gray-700  text-gray-200'  : ''}
            `}
          >
            <span>{t.message}</span>
            <button onClick={() => remove(t.id)} className="opacity-50 hover:opacity-100 shrink-0">✕</button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  return useContext(ToastContext)
}
