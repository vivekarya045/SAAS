import { useState, useEffect } from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import Swal from 'sweetalert2'
import { EventSourcePolyfill } from 'event-source-polyfill'
import { Terminal as TerminalIcon } from 'lucide-react'

import { Layout } from './components/layout/Layout'
import { DomainInput } from './components/scan/DomainInput'
import { SubdomainCard } from './components/scan/SubdomainCard'
import { SubdomainCardSubfinder } from './components/scan/SubdomainCardSubfinder'
import SubdomainDetails from './components/scan/SubdomainDetails'
import SubdomainDetailsSubfinder from './components/scan/subdomainDetailsSubfinder'
import { HeroSection } from './components/HeroSection'
import { Terminal } from './components/terminal/Terminal'
import { Login } from './components/auth/Login'
import { Register } from './components/auth/Register'
import ForgotPassword from './components/auth/ForgotPassword'
import { ProtectedRoute } from './components/auth/ProtectedRoute'
import { VerificationSuccess } from './components/auth/VerificationPage'
import VerifyOtp from './components/auth/verify-otp'
import AssetForm from './components/asset/AssetForm'
import ReconDashboard from './components/Statistics/ReconDashboard'
import { Profile } from './pages/Profile'
import { About } from './pages/About'
import { AuthProvider } from './context/AuthContext'
import type { SubdomainKnockpy, SubdomainSubfinder } from './types/subdomain'

function Dashboard() {
  const [isLoading, setIsLoading] = useState(false)
  const [knockpySubdomains, setKnockpySubdomains] = useState<SubdomainKnockpy[]>([])
  const [subfinderSubdomains, setSubfinderSubdomains] = useState<SubdomainSubfinder[]>([])
  const [selectedSubdomain, setSelectedSubdomain] = useState<SubdomainKnockpy | SubdomainSubfinder | null>(null)
  const [logs, setLogs] = useState<string[]>([])
  const [showTerminal, setShowTerminal] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedTool, setSelectedTool] = useState(() => localStorage.getItem('selectedTool') || 'knockpy')

  useEffect(() => {
    localStorage.setItem('selectedTool', selectedTool)
  }, [selectedTool])

  useEffect(() => {
    const fetchResults = async () => {
      setKnockpySubdomains([])
      setSubfinderSubdomains([])

      try {
        const endpoint = selectedTool === "knockpy" ? '/results' : '/resultssubfinder'
        const response = await fetch(`http://localhost:5000${endpoint}`, { credentials: 'include' })
        const data = await response.json()
        
        if (selectedTool === "knockpy") {
          setKnockpySubdomains(data)
        } else {
          setSubfinderSubdomains(data)
        }
      } catch (err) {
        console.error(`Failed to fetch ${selectedTool} data:`, err)
      }
    }

    fetchResults()
  }, [selectedTool])

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && showTerminal) {
        setShowTerminal(false)
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [showTerminal])

  useEffect(() => {
    document.body.style.overflow = showTerminal ? 'hidden' : ''
    return () => { document.body.style.overflow = '' }
  }, [showTerminal])

  // Handle domain scanning
  const handleScan = async (domain: string, tool: string) => {
    setIsLoading(true)
    setLogs([])
    setShowTerminal(true)
    setSelectedTool(tool)

    const scanUrl = tool === "knockpy" 
      ? `http://localhost:5000/rescan/stream?domain=${encodeURIComponent(domain)}`
      : `http://localhost:5000/rescan/stream_subfinder_dnsx_httpx?domain=${encodeURIComponent(domain)}`

    if (tool === "knockpy") {
      setKnockpySubdomains([])
    } else {
      setSubfinderSubdomains([])
    }

    const eventSource = new EventSourcePolyfill(scanUrl, {
      withCredentials: true,
      heartbeatTimeout: 1200000
    })

    eventSource.onopen = () => {
      console.log("✅ SSE connection opened")
      setLogs(prev => [...prev, "Connection established to scan server"])
    }

    eventSource.onmessage = (event) => {
      console.log("📨 Event received:", event.data)
      try {
        let rawData = event.data
        if (rawData.startsWith('data: ')) {
          rawData = rawData.substring(6)
        }
        
        const parsed = JSON.parse(rawData)
        
        if (parsed?.type === 'log') {
          setLogs(prev => [...prev, parsed.message])
        } else if (parsed?.type === 'done') {
          setLogs(prev => [...prev, parsed.message || "✅ Scan complete"])
          eventSource.close()
          setIsLoading(false)
        } else if (parsed?.type === 'error') {
          setLogs(prev => [...prev, `❌ ${parsed.message}`])
        } else if (tool === "knockpy" && parsed?.domain && !parsed?.type) {
          setKnockpySubdomains(prev => [...prev, parsed as SubdomainKnockpy])
        } else if (tool === "subfinder" && parsed?.subdomain) {
          setSubfinderSubdomains(prev => [...prev, parsed as SubdomainSubfinder])
        }
      } catch (err) {
        console.warn("Failed to parse as JSON:", event.data)
        setLogs(prev => [...prev, event.data])
      }
    }

    eventSource.onerror = (err: any) => {
      if (err && err.status === 403) {
        Swal.fire({
          icon: 'error',
          title: 'Access Forbidden',
          text: 'Please scan only your organisation subdomains.',
          background: '#000',
          color: '#fff',
          confirmButtonText: 'Got it!',
          confirmButtonColor: 'green',
          customClass: { confirmButton: 'custom-confirm-button' },
        })
      }
      console.error("❌ SSE stream error:", err)
      setLogs(prev => [...prev, "❌ Connection error occurred"])
      eventSource.close()
      setIsLoading(false)
    }

    setTimeout(() => {
      console.log("⏱️ Stream timeout reached")
      setLogs(prev => [...prev, "⏱️ Scan timeout reached - connection closed"])
      eventSource.close()
      setIsLoading(false)
    }, 10 * 60 * 60 * 1000)
  }

  return (
    <Layout>
      <HeroSection />

      <div className="space-y-8">
        <DomainInput 
          onScan={handleScan}
          isLoading={isLoading}
          selectedTool={selectedTool}
          setSelectedTool={setSelectedTool}
        />
        
        <div className="flex justify-between items-center">
          <button
            onClick={() => setShowTerminal(!showTerminal)}
            className="flex items-center space-x-2 px-4 py-2 bg-gray-800 hover:bg-gray-700 text-green-400 rounded-lg transition-colors border border-green-700"
          >
            <TerminalIcon size={18} />
            <span>{showTerminal ? 'Hide Terminal' : 'Show Terminal'}</span>
            {logs.length > 0 && (
              <span className="bg-green-500 text-black px-2 py-1 rounded-full text-xs">
                {logs.length}
              </span>
            )}
          </button>
        </div>
        
        <Terminal
          logs={logs}
          isOpen={showTerminal}
          onClose={() => setShowTerminal(false)}
          onMinimize={() => setShowTerminal(false)}
        />

        <div className="w-full flex justify-center mt-8">
          <div className="relative w-full sm:w-2/3 md:w-1/2">
            <input
              type="text"
              placeholder="Search subdomains..."
              className="w-full pl-12 pr-4 py-3 rounded-2xl text-sm text-white bg-white/5 placeholder-white/40 shadow-[inset_0_0_0.5px_rgba(255,255,255,0.2)] backdrop-blur-sm border border-white/10 focus:outline-none focus:ring-2 focus:ring-white/20 transition-all duration-300"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value.toLowerCase())}
            />
            <svg
              xmlns="http://www.w3.org/2000/svg"
              className="absolute left-4 top-1/2 -translate-y-1/2 text-white/50 h-5 w-5 pointer-events-none"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M21 21l-4.35-4.35M17 10.5A6.5 6.5 0 104 10.5a6.5 6.5 0 0013 0z"
              />
            </svg>
          </div>
        </div>

        {(selectedTool === "subfinder" ? subfinderSubdomains?.length : knockpySubdomains?.length) > 0 && (
          <>
            <div className="flex justify-between items-center">
              <h2 className="text-2xl font-bold text-white">Scan Results</h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {(selectedTool === "subfinder" ? subfinderSubdomains : knockpySubdomains)
                .filter(sub => (selectedTool === "subfinder" ? sub.subdomain : sub.domain).toLowerCase().includes(searchTerm))
                .map(subdomain =>
                  selectedTool === "subfinder" ? (
                    <SubdomainCardSubfinder
                      key={subdomain.subdomain}
                      subdomain={subdomain}
                      onSelect={() => setSelectedSubdomain(subdomain)}
                    />
                  ) : (
                    <SubdomainCard
                      key={subdomain.domain}
                      subdomain={subdomain}
                      onClick={() => setSelectedSubdomain(subdomain)}
                    />
                  )
                )}
              {(selectedTool === "subfinder" ? subfinderSubdomains : knockpySubdomains)
                .filter(sub => (selectedTool === "subfinder" ? sub.subdomain : sub.domain).toLowerCase().includes(searchTerm))
                .length === 0 && (
                  <div className="text-white text-center col-span-full">
                    No subdomains found.
                  </div>
                )}
            </div>
          </>
        )}

        {selectedSubdomain && (
          selectedTool === "subfinder" ? (
            <SubdomainDetailsSubfinder
              subdomain={selectedSubdomain as SubdomainSubfinder}
              onClose={() => setSelectedSubdomain(null)}
            />
          ) : (
            <SubdomainDetails
              subdomain={selectedSubdomain as SubdomainKnockpy}
              onClose={() => setSelectedSubdomain(null)}
            />
          )
        )}
      </div>
    </Layout>
  )
}

function App() {
  return (
    <>
      <Toaster position="top-right" reverseOrder={false} />
      <AuthProvider>
        <Router>
          <Routes>
            {/* Public Routes */}
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/verify-otp" element={<VerifyOtp />} />
            
            {/* Protected Routes */}
            <Route path="/verification-success" element={<ProtectedRoute><VerificationSuccess /></ProtectedRoute>} />
            <Route path="/" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/dashboard" element={<ProtectedRoute><ReconDashboard /></ProtectedRoute>} />
            <Route path="/assets" element={<ProtectedRoute><AssetForm /></ProtectedRoute>} />
            <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
            <Route path="/about" element={<ProtectedRoute><About /></ProtectedRoute>} />
            
            {/* Catch All */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Router>
      </AuthProvider>
    </>
  )
}

export default App
