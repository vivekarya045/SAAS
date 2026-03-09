import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'

import { Login } from './components/auth/Login'
import { Register } from './components/auth/Register'
import ForgotPassword from './components/auth/ForgotPassword'
import { ProtectedRoute } from './components/auth/ProtectedRoute'
import { VerificationSuccess } from './components/auth/VerificationPage'
import VerifyOtp from './components/auth/verify-otp'
import { HeroSection } from './components/HeroSection'
import HexStrikeScan from './components/scan/HexStrikeScan'
import ReconDashboard from './components/Statistics/ReconDashboard'
import AssetForm from './components/asset/AssetForm'
import { Profile } from './pages/Profile'
import { About } from './pages/About'
import { Layout } from './components/layout/Layout'
import { AuthProvider } from './context/AuthContext'

function HomePage() {
  return (
    <Layout>
      <HeroSection />
    </Layout>
  )
}

function ScanPage() {
  return (
    <Layout>
      <HexStrikeScan />
    </Layout>
  )
}

function DashboardPage() {
  return (
    <Layout>
      <ReconDashboard />
    </Layout>
  )
}

function AssetsPage() {
  return (
    <Layout>
      <AssetForm />
    </Layout>
  )
}

function ProfilePage() {
  return (
    <Layout>
      <Profile />
    </Layout>
  )
}

function AboutPage() {
  return (
    <Layout>
      <About />
    </Layout>
  )
}

function App() {
  return (
    <AuthProvider>
      <Router>
        <Routes>
          {/* Public routes */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/verify-otp" element={<VerifyOtp />} />
          <Route path="/auth/verify" element={<VerificationSuccess />} />

          {/* Protected routes */}
          <Route path="/" element={<ProtectedRoute><HomePage /></ProtectedRoute>} />
          <Route path="/about" element={<ProtectedRoute><AboutPage /></ProtectedRoute>} />
          <Route path="/scan" element={<ProtectedRoute><ScanPage /></ProtectedRoute>} />
          <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
          <Route path="/assets" element={<ProtectedRoute><AssetsPage /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />

          {/* Catch all */}
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>

        <Toaster position="top-right" />
      </Router>
    </AuthProvider>
  )
}

export default App
