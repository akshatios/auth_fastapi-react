// src/pages/Login.jsx
// Explanation:
// - Login page allows login with email/password and provides a Google login button.
// - On success, cookies are set server-side; we simply redirect to /home.
// - Basic error handling is shown.

import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api from '../lib/api'

export default function Login() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const onSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await api.post('/login', { email, password })
      navigate('/home')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  const onGoogle = async () => {
    try {
      const { data } = await api.get('/google-login')
      if (data?.auth_url) {
        window.location.href = data.auth_url
      }
    } catch (e) {
      setError('Google login not available')
    }
  }

  return (
    <div className="bg-white p-6 rounded shadow">
      <h1 className="text-2xl font-bold mb-4">Login</h1>
      {error && <div className="text-red-600 mb-2">{error}</div>}
      <form onSubmit={onSubmit} className="space-y-3">
        <input className="w-full border p-2 rounded" placeholder="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <input className="w-full border p-2 rounded" placeholder="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <button disabled={loading} className="w-full bg-blue-600 text-white p-2 rounded">
          {loading ? 'Signing in...' : 'Login'}
        </button>
      </form>
      <button onClick={onGoogle} className="mt-3 w-full bg-red-600 text-white p-2 rounded">Continue with Google</button>
      <div className="mt-3 text-sm">
        <Link className="text-blue-600" to="/forgot-password">Forgot password?</Link>
        <span className="mx-2">•</span>
        <Link className="text-blue-600" to="/register">Create account</Link>
      </div>
    </div>
  )
}
