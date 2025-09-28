// src/main.jsx
// Explanation:
// - React app entry point. Sets up React Router and renders the App component.
// - Imports Tailwind CSS entry so styles are applied.

import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './styles/index.css'

const root = createRoot(document.getElementById('root'))
root.render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>
)
