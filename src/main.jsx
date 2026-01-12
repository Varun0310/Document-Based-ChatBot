import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import Bot_UI from './components/Bot_UI.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
    <Bot_UI />
  </StrictMode>,
)
