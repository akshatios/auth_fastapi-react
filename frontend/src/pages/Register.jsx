// src/pages/Register.jsx
// Explanation:
// - Registration page with form fields: first name, last name, email, username, password, phone.
// - Calls POST /register. On success, navigates to /verify-otp with email in state so user can enter OTP.
// - Shows basic error handling.

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../lib/api'

export default function Register() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    first_name: '',
    last_name: '',
    email: '',
    username: '',
    password: '',
    phone: ''
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const onChange = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  const onSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await api.post('/register', form)
      navigate('/verify-otp', { state: { email: form.email } })
    } catch (err) {
      setError(err?.response?.data?.detail || 'Registration failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-white p-6 rounded shadow">
      <h1 className="text-2xl font-bold mb-4">Register</h1>
      {error && <div className="text-red-600 mb-2">{error}</div>}
      <form onSubmit={onSubmit} className="space-y-3">
        <input className="w-full border p-2 rounded" name="first_name" placeholder="First Name" value={form.first_name} onChange={onChange} required />
        <input className="w-full border p-2 rounded" name="last_name" placeholder="Last Name" value={form.last_name} onChange={onChange} required />
        <input className="w-full border p-2 rounded" name="email" type="email" placeholder="Email" value={form.email} onChange={onChange} required />
        <input className="w-full border p-2 rounded" name="username" placeholder="Username" value={form.username} onChange={onChange} required />
        <input className="w-full border p-2 rounded" name="password" type="password" placeholder="Password" value={form.password} onChange={onChange} required />
        <input className="w-full border p-2 rounded" name="phone" placeholder="Phone" value={form.phone} onChange={onChange} />
        <button disabled={loading} className="w-full bg-blue-600 text-white p-2 rounded">
          {loading ? 'Submitting...' : 'Sign Up'}
        </button>
      </form>
    </div>
  )
}
