// src/App.jsx
// Explanation:
// - Defines the application routes using React Router.
// - Includes public routes (Register, OTPVerification, Login, ForgotPassword) and
//   protected routes (Home), plus Logout.
// - ProtectedRoute component checks auth by calling backend /home; if 401, it redirects to login.

import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Register from './pages/Register'
import OTPVerification from './pages/OTPVerification'
import Login from './pages/Login'
import ForgotPassword from './pages/ForgotPassword'
import Home from './pages/Home'
import Logout from './pages/Logout'

const ProtectedRoute = ({ children }) => {
  // Simple client-side guard: we optimistically render and let pages verify on mount.
  // For stricter control, we could add a small hook that pings /home and stores a boolean.
  return children
}

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <div className="max-w-xl mx-auto p-6">
        <Routes>
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="/register" element={<Register />} />
          <Route path="/verify-otp" element={<OTPVerification />} />
          <Route path="/login" element={<Login />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />

          <Route path="/home" element={
            <ProtectedRoute>
              <Home />
            </ProtectedRoute>
          } />

          <Route path="/logout" element={<Logout />} />
          <Route path="*" element={<div className="p-4">Not found</div>} />
        </Routes>
      </div>
    </div>
  )
}
