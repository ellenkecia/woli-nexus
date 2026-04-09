import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { ToastProvider } from './components/Toast'
import HomePage from './pages/HomePage'
import DossiePage from './pages/DossiePage'
import ProspeccaoPage from './pages/ProspeccaoPage'
import AutoProspeccaoPage from './pages/AutoProspeccaoPage'
import ConfigPage from './pages/ConfigPage'

function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/empresa/:id" element={<DossiePage />} />
          <Route path="/prospeccao" element={<ProspeccaoPage />} />
          <Route path="/auto-prospeccao" element={<AutoProspeccaoPage />} />
          <Route path="/configuracoes" element={<ConfigPage />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  )
}

export default App
