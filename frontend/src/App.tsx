import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { About } from './pages/About'
import { Analyse } from './pages/Analyse'
import { History } from './pages/History'
import { Home } from './pages/Home'
import { ModelEvaluation } from './pages/ModelEvaluation'
import { NotFound } from './pages/NotFound'
import { Results } from './pages/Results'
import { SessionProvider } from './lib/session'

export default function App() {
  return (
    <BrowserRouter>
      <SessionProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="analyse" element={<Analyse />} />
            <Route path="results" element={<Results />} />
            <Route path="history" element={<History />} />
            <Route path="history/:id" element={<History />} />
            <Route path="model" element={<ModelEvaluation />} />
            <Route path="about" element={<About />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </SessionProvider>
    </BrowserRouter>
  )
}
