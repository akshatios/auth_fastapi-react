// src/pages/OTPVerification.jsx
// Explanation:
// - OTP verification page: user inputs the OTP code received in email to activate account.
// - Calls POST /verify-otp. On success, navigates to /login.

import React, { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import api from '../lib/api'

export default function OTPVerification() {
  const navigate = useNavigate()
  const location = useLocation()
  const emailFromState = location.state?.email || ''
  const [email, setEmail] = useState(emailFromState)
  const [otp, setOtp] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const onSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setMessage('')
    setLoading(true)
    try {
      await api.post('/verify-otp', { email, otp })
      setMessage('Account verified! Redirecting to login...')
      setTimeout(() => navigate('/login'), 1000)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Verification failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-white p-6 rounded shadow">
      <h1 className="text-2xl font-bold mb-4">Verify OTP</h1>
      {message && <div className="text-green-700 mb-2">{message}</div>}
      {error && <div className="text-red-600 mb-2">{error}</div>}
      <form onSubmit={onSubmit} className="space-y-3">
        <input className="w-full border p-2 rounded" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" type="email" required />
        <input className="w-full border p-2 rounded" value={otp} onChange={(e) => setOtp(e.target.value)} placeholder="OTP" required />
        <button disabled={loading} className="w-full bg-blue-600 text-white p-2 rounded">
          {loading ? 'Verifying...' : 'Verify'}
        </button>
      </form>
    </div>
  )
}
