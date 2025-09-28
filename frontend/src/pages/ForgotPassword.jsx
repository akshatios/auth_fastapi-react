// src/pages/ForgotPassword.jsx
// Explanation:
// - Asks for user email to request an OTP for password reset. Then shows fields for OTP
//   and new password to complete reset. Calls POST /forgot-password and /reset-password.

import React, { useState } from 'react'
import api from '../lib/api'

export default function ForgotPassword() {
  const [step, setStep] = useState(1)
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const requestOtp = async (e) => {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await api.post('/forgot-password', { email })
      setMessage('If the email exists, an OTP has been sent.')
      setStep(2)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Request failed')
    }
  }

  const resetPassword = async (e) => {
    e.preventDefault()
    setError('')
    setMessage('')
    try {
      await api.post('/reset-password', { email, otp, new_password: newPassword })
      setMessage('Password reset successful. You can login now.')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Reset failed')
    }
  }

  return (
    <div className="bg-white p-6 rounded shadow">
      <h1 className="text-2xl font-bold mb-4">Forgot Password</h1>
      {message && <div className="text-green-700 mb-2">{message}</div>}
      {error && <div className="text-red-600 mb-2">{error}</div>}

      {step === 1 && (
        <form onSubmit={requestOtp} className="space-y-3">
          <input className="w-full border p-2 rounded" placeholder="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <button className="w-full bg-blue-600 text-white p-2 rounded">Send OTP</button>
        </form>
      )}

      {step === 2 && (
        <form onSubmit={resetPassword} className="space-y-3">
          <input className="w-full border p-2 rounded" placeholder="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <input className="w-full border p-2 rounded" placeholder="OTP" value={otp} onChange={(e) => setOtp(e.target.value)} required />
          <input className="w-full border p-2 rounded" placeholder="New Password" type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required />
          <button className="w-full bg-green-600 text-white p-2 rounded">Reset Password</button>
        </form>
      )}
    </div>
  )
}
