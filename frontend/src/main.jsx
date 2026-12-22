import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import Access from './Access.jsx'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <Access><App /></Access>
  </StrictMode>,
)
