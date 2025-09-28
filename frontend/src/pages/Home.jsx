// src/pages/Home.jsx
// Explanation:
// - Protected home page. On mount it calls GET /home to verify authentication and
//   fetch the current user id. If the call fails with 401, the axios interceptor
//   will attempt a refresh and redirect to /login if needed.

import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../lib/api'

export default function Home() {
  const [message, setMessage] = useState('')
  const [userId, setUserId] = useState('')

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get('/home')
        setMessage(data?.message || 'Welcome!')
        setUserId(data?.user_id || '')
      } catch (e) {
        // handled by interceptor
      }
    })()
  }, [])

  return (
    <div className="bg-white p-6 rounded shadow">
      <h1 className="text-2xl font-bold mb-4">Home</h1>
      <div className="mb-2">{message}</div>
      {userId && <div className="text-sm text-gray-600">Your user id: {userId}</div>}
      <Link to="/logout" className="inline-block mt-4 bg-gray-800 text-white px-4 py-2 rounded">Logout</Link>
    </div>
  )
}
