import React, { useState, useEffect, useRef } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { EventSourcePolyfill } from 'event-source-polyfill';
import { Shield, Zap, CheckCircle, XCircle, Clock, Brain, Search, Globe, Activity, AlertTriangle } from 'lucide-react';
import { API_CONFIG } from '@/config/api';
import SubdomainCardSubfinder from './SubdomainCardSubfinder';
import { Terminal } from '@/components/terminal/Terminal';

const API_BASE_URL = API_CONFIG.baseURL;
const STREAM_RECONNECT_MAX_ATTEMPTS = 0; // 0 => unlimited
const RESULT_POLL_MAX_ATTEMPTS = 0; // 0 => unlimited
const RESULT_POLL_INTERVAL_MS = 5000;

const HexStrikeScan = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const domainFromState = (location.state as any)?.domain || '';
  const showLatest = (location.state as any)?.showLatest || false;

  const [domain, setDomain] = useState(domainFromState);
  const [scanning, setScanning] = useState(false);
  const [results, setResults] = useState<any>(null);
  const [error, setError] = useState('');
  const [logs, setLogs] = useState<string[]>([]);
  const [showTerminal, setShowTerminal] = useState(false);
  const [riskAnalysisComplete, setRiskAnalysisComplete] = useState(false);
  const [scanStarted, setScanStarted] = useState(false);
  const [elapsedTime, setElapsedTime] = useState(0);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const hasAutoStarted = useRef(false);
  const reconnectAttemptsRef = useRef(0);

  // Auto-start scan when domain comes from home page, or load latest scan
  useEffect(() => {
    if (domainFromState && !hasAutoStarted.current) {
      hasAutoStarted.current = true;
      launchScan(domainFromState);
    } else if (showLatest && !hasAutoStarted.current) {
      hasAutoStarted.current = true;
      loadLatestScan();
    }
  }, [domainFromState, showLatest]);

  // ESC to close terminal
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && showTerminal) setShowTerminal(false);
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [showTerminal]);

  // Elapsed timer
  useEffect(() => {
    if (scanning) {
      setElapsedTime(0);
      timerRef.current = setInterval(() => setElapsedTime(prev => prev + 1), 1000);
    } else if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    return () => { if (timerRef.current) clearInterval(timerRef.current); };
  }, [scanning]);

  const formatTime = (seconds: number) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  const launchScan = async (targetDomain: string) => {
    if (!targetDomain) { setError('Please enter a domain'); return; }

    setError('');
    setScanning(true);
    setScanStarted(true);
    setResults(null);
    setLogs([]);
    setShowTerminal(true);
    setRiskAnalysisComplete(false);
    reconnectAttemptsRef.current = 0;

    try {
      const response = await fetch(`${API_BASE_URL}/api/scans/hexstrike`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({
          domain: targetDomain,
          scan_type: 'comprehensive',
          async_mode: true,
        }),
      });

      const data = await response.json();

      if (response.ok) {
        streamScanLogs(data.scan_id);
      } else {
        setError(data.error || 'Failed to start scan');
        setScanning(false);
      }
    } catch {
      setError('Failed to connect to server');
      setScanning(false);
    }
  };

  const streamScanLogs = (scanId: string) => {
    const eventSource = new EventSourcePolyfill(
      `${API_BASE_URL}/api/scans/hexstrike/${scanId}/stream`,
      { withCredentials: true, heartbeatTimeout: 1200000 }
    );

    eventSource.onopen = () => {
      setLogs(prev => [...prev, '⚡ Connected — HexStrike ultra-fast scan initiated']);
    };

    eventSource.onmessage = (event: any) => {
      try {
        let rawData = event.data;
        if (rawData.startsWith('data: ')) rawData = rawData.substring(6);
        const parsed = JSON.parse(rawData);

        if (parsed?.type === 'log') {
          setLogs(prev => [...prev, parsed.message]);
        } else if (parsed?.type === 'done') {
          setLogs(prev => [...prev, parsed.message || '✅ Scan complete']);
          eventSource.close();
          setScanning(false);
          fetchScanResults(scanId);
        } else if (parsed?.type === 'error') {
          setLogs(prev => [...prev, `❌ ${parsed.message}`]);
        }
      } catch {
        setLogs(prev => [...prev, event.data]);
      }
    };

    eventSource.onerror = () => {
      eventSource.close();

      if (!scanning) {
        return;
      }

      reconnectAttemptsRef.current += 1;
      const attempt = reconnectAttemptsRef.current;

      const canRetry = STREAM_RECONNECT_MAX_ATTEMPTS === 0 || attempt <= STREAM_RECONNECT_MAX_ATTEMPTS;

      if (canRetry) {
        const retryMs = Math.min(2000 * attempt, 10000);
        const suffix = STREAM_RECONNECT_MAX_ATTEMPTS > 0
          ? ` (attempt ${attempt}/${STREAM_RECONNECT_MAX_ATTEMPTS})`
          : ` (attempt ${attempt})`;
        setLogs(prev => [...prev, `⚠️ Stream interrupted — reconnecting${suffix}...`]);
        setTimeout(() => streamScanLogs(scanId), retryMs);
        return;
      }

      setLogs(prev => [...prev, '⚠️ Stream unavailable — switching to result polling...']);
      pollForResults(scanId);
    };
  };

  const pollForResults = async (scanId: string, maxAttempts = RESULT_POLL_MAX_ATTEMPTS, intervalMs = RESULT_POLL_INTERVAL_MS) => {
    let attempts = 0;
    while (maxAttempts === 0 || attempts < maxAttempts) {
      const done = await fetchScanResults(scanId, true);
      if (done) return;
      attempts += 1;
      await new Promise(resolve => setTimeout(resolve, intervalMs));
    }

    setScanning(false);
    setError('Scan is taking longer than expected. Please refresh and check latest scan.');
  };

  const fetchScanResults = async (scanId: string, keepPolling = false) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/scans/hexstrike/${scanId}/results`, {
        credentials: 'include',
      });
      if (response.ok) {
        const data = await response.json();
        const status = data?.scan?.status;

        if (keepPolling && status !== 'completed' && status !== 'failed') {
          return false;
        }

        setResults(data);
        setScanning(false);
        setRiskAnalysisComplete(status === 'completed');
        return true;
      }
      return false;
    } catch (err) {
      console.error('Failed to fetch results:', err);
      return false;
    }
  };

  const loadLatestScan = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/scans/hexstrike?limit=1`, { credentials: 'include' });
      if (res.ok) {
        const data = await res.json();
        if (data.scans?.length > 0) {
          const latestScan = data.scans[0];
          setDomain(latestScan.domain || '');
          setScanStarted(true);
          await fetchScanResults(latestScan._id);
        }
      }
    } catch (err) {
      console.error('Failed to load latest scan:', err);
    }
  };

  const handleManualScan = (e: React.FormEvent) => {
    e.preventDefault();
    if (domain.trim()) launchScan(domain.trim());
  };

  // Filter out NXDOMAIN / invalid subdomains from display
  const validResults = results?.results?.filter((r: any) => {
    if (r.nxdomain) return false;
    // No DNS resolution and no HTTP response = invalid
    if (
      !r.httpx_status_code &&
      !r.status_code &&
      (!r.dnsx_a || (Array.isArray(r.dnsx_a) && r.dnsx_a.length === 0)) &&
      (!r.httpx_a || (Array.isArray(r.httpx_a) && r.httpx_a.length === 0))
    ) {
      return false;
    }
    return true;
  }) || [];

  const totalSubdomains = results?.scan?.total_subdomains || validResults.length || 0;
  
  // Compute totals from backend OR fallback: client-side aggregation from results array
  const totalVulns = results?.scan?.total_vulnerabilities ?? (
    validResults.reduce((sum: number, r: any) => sum + (r.vulnerabilities?.length || 0), 0) || 0
  );
  const totalPorts = results?.scan?.total_ports ?? (
    validResults.reduce((sum: number, r: any) => {
      const ports = r.open_ports || r.nmap?.open_ports || [];
      return sum + (Array.isArray(ports) ? ports.length : 0);
    }, 0) || 0
  );

  return (
    <div className="min-h-screen bg-[var(--color-background)]">
      <Terminal
        logs={logs}
        isOpen={showTerminal}
        onClose={() => setShowTerminal(false)}
        onMinimize={() => setShowTerminal(false)}
      />

      <div className="container mx-auto px-4 py-8 space-y-8">
        {/* Header Bar */}
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-purple-600 to-blue-600 rounded-xl">
              <Shield className="w-7 h-7 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">HexStrike AI Scanner</h1>
              <p className="text-white/50 text-sm">Ultra-fast comprehensive scan • 150+ tools • AI risk analysis</p>
            </div>
          </div>

          {/* Live status pill */}
          {scanning && (
            <div className="flex items-center gap-3 px-4 py-2 rounded-full bg-purple-500/20 border border-purple-500/40">
              <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse" />
              <span className="text-purple-300 text-sm font-medium">Scanning {domain}</span>
              <span className="text-white/70 text-sm font-mono">{formatTime(elapsedTime)}</span>
            </div>
          )}
        </div>

        {/* If no auto-start domain, show a compact scan input */}
        {!scanStarted && (
          <div className="max-w-2xl mx-auto">
            <form onSubmit={handleManualScan} className="relative group">
              <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-purple-500/20 to-blue-500/20 blur-xl opacity-60 group-hover:opacity-100 transition-opacity duration-300" />
              <div className="relative flex items-center bg-white/5 backdrop-blur-md border border-white/20 rounded-xl overflow-hidden group-hover:border-purple-500/50 transition-all duration-300">
                <Search className="w-5 h-5 text-white/50 ml-4 shrink-0" />
                <input
                  type="text"
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  placeholder="Enter domain to scan (e.g., example.com)"
                  className="w-full px-4 py-4 bg-transparent text-white placeholder-white/50 focus:outline-none text-lg"
                />
                <button
                  type="submit"
                  disabled={!domain.trim()}
                  className="shrink-0 px-6 py-4 bg-gradient-to-r from-purple-600 to-blue-600 text-white font-semibold hover:from-purple-700 hover:to-blue-700 transition-all duration-300 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2"
                >
                  <Zap className="w-4 h-4" />
                  Scan Now
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="p-4 bg-red-500/10 border border-red-500/30 text-red-300 rounded-xl flex items-center gap-3">
            <AlertTriangle className="w-5 h-5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Scanning Animation */}
        {scanning && (
          <div className="text-center py-12 space-y-6">
            {/* Animated radar */}
            <div className="relative w-32 h-32 mx-auto">
              <div className="absolute inset-0 rounded-full border-2 border-purple-500/30 animate-ping" style={{animationDuration: '2s'}} />
              <div className="absolute inset-2 rounded-full border-2 border-blue-500/30 animate-ping" style={{animationDuration: '2.5s'}} />
              <div className="absolute inset-4 rounded-full border-2 border-purple-500/30 animate-ping" style={{animationDuration: '3s'}} />
              <div className="absolute inset-0 flex items-center justify-center">
                <Activity className="w-10 h-10 text-purple-400 animate-pulse" />
              </div>
            </div>

            <div>
              <h2 className="text-xl font-bold text-white mb-2">Scanning {domain}</h2>
              <p className="text-white/50 text-sm">
                Ultra-fast comprehensive scan in progress • All tools running in parallel
              </p>
              <p className="text-purple-400 font-mono text-lg mt-3">{formatTime(elapsedTime)}</p>
            </div>

            <button
              onClick={() => setShowTerminal(true)}
              className="px-6 py-2 rounded-lg bg-white/10 border border-white/20 text-white/80 hover:bg-white/20 transition-all text-sm"
            >
              View Live Terminal Logs ({logs.length} entries)
            </button>
          </div>
        )}

        {/* Results */}
        {results && results.scan?.status === 'completed' && (
          <>
            {/* Summary Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="p-5 rounded-xl bg-gradient-to-br from-blue-500/10 to-blue-600/5 border border-blue-500/20">
                <div className="flex items-center gap-2 mb-2">
                  <Globe className="w-4 h-4 text-blue-400" />
                  <span className="text-blue-300 text-xs font-medium uppercase tracking-wide">Subdomains</span>
                </div>
                <div className="text-3xl font-bold text-white">{totalSubdomains}</div>
              </div>
              <div className="p-5 rounded-xl bg-gradient-to-br from-red-500/10 to-red-600/5 border border-red-500/20">
                <div className="flex items-center gap-2 mb-2">
                  <AlertTriangle className="w-4 h-4 text-red-400" />
                  <span className="text-red-300 text-xs font-medium uppercase tracking-wide">Vulnerabilities</span>
                </div>
                <div className="text-3xl font-bold text-white">{totalVulns}</div>
              </div>
              <div className="p-5 rounded-xl bg-gradient-to-br from-emerald-500/10 to-emerald-600/5 border border-emerald-500/20">
                <div className="flex items-center gap-2 mb-2">
                  <Zap className="w-4 h-4 text-emerald-400" />
                  <span className="text-emerald-300 text-xs font-medium uppercase tracking-wide">Open Ports</span>
                </div>
                <div className="text-3xl font-bold text-white">{totalPorts}</div>
              </div>
              <div className="p-5 rounded-xl bg-gradient-to-br from-purple-500/10 to-purple-600/5 border border-purple-500/20">
                <div className="flex items-center gap-2 mb-2">
                  <Brain className="w-4 h-4 text-purple-400" />
                  <span className="text-purple-300 text-xs font-medium uppercase tracking-wide">AI Analysis</span>
                </div>
                <div className="text-lg font-bold text-white mt-1">
                  {riskAnalysisComplete ? (
                    <span className="flex items-center gap-2">
                      <CheckCircle className="w-5 h-5 text-green-400" /> Complete
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      <Clock className="w-5 h-5 text-yellow-400 animate-spin" /> Pending
                    </span>
                  )}
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-wrap items-center gap-3">
              <button
                onClick={() => setShowTerminal(true)}
                className="px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white/80 hover:bg-white/20 transition-all text-sm"
              >
                View Logs ({logs.length})
              </button>
              <button
                onClick={() => { 
                  hasAutoStarted.current = false;
                  setScanStarted(false);
                  setResults(null);
                  setLogs([]);
                  setDomain('');
                  setRiskAnalysisComplete(false);
                  navigate('/', { replace: true });
                }}
                className="px-4 py-2 rounded-lg bg-purple-600/20 border border-purple-500/30 text-purple-300 hover:bg-purple-600/30 transition-all text-sm"
              >
                New Scan
              </button>
            </div>

            {/* Subdomain Cards */}
            {validResults.length > 0 && (
              <div>
                <h2 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                  <Globe className="w-5 h-5 text-blue-400" />
                  Discovered Subdomains ({validResults.length})
                </h2>
                <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
                  {validResults.map((subdomain: any, idx: number) => (
                    <SubdomainCardSubfinder
                      key={subdomain.subdomain || idx}
                      subdomain={subdomain}
                      onSelect={() => {}}
                    />
                  ))}
                </div>
              </div>
            )}

            {/* No results */}
            {validResults.length === 0 && (
              <div className="text-center py-12">
                <Globe className="w-12 h-12 text-white/20 mx-auto mb-3" />
                <p className="text-white/50">No subdomains discovered for this domain.</p>
              </div>
            )}
          </>
        )}

        {/* Scan Failed */}
        {results && results.scan?.status === 'failed' && (
          <div className="p-6 rounded-xl bg-red-500/10 border border-red-500/30 space-y-3">
            <div className="flex items-center gap-3">
              <XCircle className="w-6 h-6 text-red-400" />
              <h3 className="text-lg font-bold text-red-300">Scan Failed</h3>
            </div>
            <p className="text-red-200/80">{results.scan.error || 'Unknown error occurred'}</p>
            <button
              onClick={() => launchScan(domain)}
              className="px-4 py-2 rounded-lg bg-red-500/20 border border-red-500/30 text-red-300 hover:bg-red-500/30 transition-all text-sm"
            >
              Retry Scan
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default HexStrikeScan;
