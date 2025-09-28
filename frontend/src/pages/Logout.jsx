// src/pages/Logout.jsx
// Explanation:
// - Logout page calls POST /logout, which clears cookies and removes the refresh token
//   record from the database. Then it redirects back to /login.

import React, { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../lib/api'

export default function Logout() {
  const navigate = useNavigate()
  useEffect(() => {
    (async () => {
      try {
        await api.post('/logout')
      } catch {}
      navigate('/login', { replace: true })
    })()
  }, [navigate])

  return (
    <div className="bg-white p-6 rounded shadow">Logging out...</div>
  )
}
