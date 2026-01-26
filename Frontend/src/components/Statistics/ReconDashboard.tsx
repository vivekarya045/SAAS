import { useState, useEffect } from 'react';
import type { ReactNode } from 'react';
import { Shield, Search, AlertTriangle, Clock, Download, Code, Play, Globe, Server, Activity, RefreshCw, FileJson } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Layout } from '../layout/Layout';

// Mock UI components
const Card = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <div className={`bg-slate-800/50 border rounded-lg ${className}`}>
    {children}
  </div>
);

const CardHeader = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <div className={`p-6 pb-4 ${className}`}>
    {children}
  </div>
);

const CardTitle = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <h3 className={`text-lg font-semibold ${className}`}>
    {children}
  </h3>
);

const CardDescription = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <p className={`text-sm text-slate-400 mt-1 ${className}`}>
    {children}
  </p>
);

const CardContent = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <div className={`p-6 pt-0 ${className}`}>
    {children}
  </div>
);

const Button = ({ 
  children, 
  className = "", 
  variant = "default", 
  size = "default", 
  onClick, 
  disabled 
}: { 
  children: ReactNode; 
  className?: string; 
  variant?: string; 
  size?: string; 
  onClick?: () => void; 
  disabled?: boolean 
}) => {
  const baseClasses = "inline-flex items-center justify-center rounded-md font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none";
  const variants: Record<string, string> = {
    default: "bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-700 hover:to-cyan-700 text-white",
    outline: "border border-slate-600 bg-transparent hover:bg-slate-700 text-slate-300"
  };
  const sizes: Record<string, string> = {
    default: "h-10 px-4 py-2",
    sm: "h-9 px-3 text-sm"
  };
  
  return (
    <button 
      className={`${baseClasses} ${variants[variant] || variants["default"]} ${sizes[size] || sizes["default"]} ${className}`}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
};

const Table = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <div className={`relative w-full overflow-auto ${className}`}>
    <table className="w-full caption-bottom text-sm">
      {children}
    </table>
  </div>
);

const TableHeader = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <thead className={className}>
    {children}
  </thead>
);

const TableBody = ({ children }: { children: ReactNode }) => (
  <tbody>
    {children}
  </tbody>
);

const TableRow = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <tr className={`border-b transition-colors hover:bg-slate-700/50 ${className}`}>
    {children}
  </tr>
);

const TableHead = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <th className={`h-12 px-4 text-left align-middle font-medium ${className}`}>
    {children}
  </th>
);

const TableCell = ({ children, className = "" }: { children: ReactNode; className?: string }) => (
  <td className={`p-4 align-middle ${className}`}>
    {children}
  </td>
);

// Interfaces
interface SubdomainData {
  subdomain?: string;
  domain?: string; // Added for Knockpy support
  httpx_status_code?: number;
  httpx_tls_probe_status?: string;
  httpx_tls_issuer_cn?: string;
  httpx_tls_not_after?: string;
  httpx_url?: string;
  httpx_tech?: string[];
  httpx_webserver?: string;
  httpx_port?: number | string;
  httpx_title?: string;
  dnsx_a?: string | string[];
  dnsx_host?: string;
  title?: string;
  technology?: string;
  status_code?: number;
  [key: string]: unknown;
}

interface TrendData {
  _id: string;
  scanned_at_clean: string;
  subdomains: number;
  count: number;
}

export default function ReconDashboard() {
  const [data, setData] = useState<SubdomainData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  const [autoRefresh] = useState(false);
  const [scanType, setScanType] = useState<'subfinder' | 'knockpy'>('subfinder');
  const [autoDetected, setAutoDetected] = useState(false);
  const [graphKey, setGraphKey] = useState(Date.now()); // Force graph remount
  const [scanJsonData, setScanJsonData] = useState<any>(null); // JSON data state

  // Auto-detect which scan type has data
  const autoDetectScanType = async () => {
    if (autoDetected) return; // Only run once
    
    try {
      // Try subfinder first
      const subfinderRes = await fetch('http://localhost:5000/resultssubfinderchart', {
        method: 'GET',
        credentials: 'include',
      });

      if (subfinderRes.ok) {
        const subfinderData = await subfinderRes.json();
        if (Array.isArray(subfinderData) && subfinderData.length > 0) {
          console.log('✅ Auto-detected: Using Subfinder data');
          setScanType('subfinder');
          setAutoDetected(true);
          return;
        }
      }

      // Try knockpy if subfinder empty
      const knockpyRes = await fetch('http://localhost:5000/results', {
        method: 'GET',
        credentials: 'include',
      });

      if (knockpyRes.ok) {
        const knockpyData = await knockpyRes.json();
        if (Array.isArray(knockpyData) && knockpyData.length > 0) {
          console.log('✅ Auto-detected: Using Knockpy data');
          setScanType('knockpy');
          setAutoDetected(true);
          return;
        }
      }

      console.log('⚠️ No data found in either collection');
      setAutoDetected(true);
    } catch (err) {
      console.error('❌ Auto-detection failed:', err);
      setAutoDetected(true);
    }
  };

  const fetchData = async (scanId: string | null = null) => {
    try {
      setLoading(true);
      
      const validScanId = scanId ? String(scanId) : null;

      // Choose endpoint based on scan type
      const baseEndpoint = scanType === 'subfinder' 
        ? 'resultssubfinderchart' 
        : 'results';

      // Add timestamp for cache-busting
      const timestamp = Date.now();
      const url = validScanId
        ? `http://localhost:5000/${baseEndpoint}?scan_id=${encodeURIComponent(validScanId)}&_t=${timestamp}`
        : `http://localhost:5000/${baseEndpoint}?_t=${timestamp}`;
      
      console.log(`🔄 [${scanType}] Fetching main data from:`, url);

      const response = await fetch(url, {
        method: 'GET',
        credentials: 'include',
        cache: 'no-store',
        headers: {
          'Cache-Control': 'no-cache, no-store, must-revalidate',
          'Pragma': 'no-cache',
          'Expires': '0'
        }
      });

      if (!response.ok) {
        if (response.status === 404) {
          setData([]);
          setLastUpdate(new Date());
          setError(null);
          setLoading(false);
          return;
        }
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      // Normalize data: ensure all items have a 'subdomain' field
      // Knockpy uses 'domain' field, Subfinder uses 'subdomain'
      const normalizedData = Array.isArray(result) 
        ? result.map(item => ({
            ...item,
            subdomain: item.subdomain || item.domain || 'Unknown'
          }))
        : [];
      
      setData(normalizedData);
      setLastUpdate(new Date());
      setError(null);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error occurred';
      setError(errorMessage);
      console.error('❌ Error fetching data:', err);
    } finally {
      setLoading(false);
    }
  };

  const [trendData, setTrendData] = useState<TrendData[]>([]);
  const [trendLoading, setTrendLoading] = useState(false);

  // Fetch trend data whenever scanType changes
  const fetchTrendData = async () => {
    try {
      setTrendLoading(true);
      setTrendData([]); // Clear immediately
      setGraphKey(Date.now()); // Force remount immediately
      
      // Force a small delay to ensure state updates
      await new Promise(resolve => setTimeout(resolve, 50));
      
      const timestamp = Date.now();
      const url = `http://localhost:5000/scan-trends?scan_type=${scanType}&_t=${timestamp}&nocache=${Math.random()}`;
      
      console.log(`🔄 [${scanType}] Fetching trend data from:`, url);
      
      const res = await fetch(url, {
        credentials: "include",
        cache: "no-store",
        headers: {
          'Cache-Control': 'no-cache, no-store, must-revalidate',
          'Pragma': 'no-cache',
          'Expires': '0'
        }
      });

      if (!res.ok) {
        if (res.status === 404) {
          console.log(`⚠️ [${scanType}] No trend data found`);
          setTrendData([]);
          return;
        }
        throw new Error(`HTTP ${res.status}`);
      }

      const result = await res.json();
      console.log(`✅ [${scanType}] Received ${result.length} trend points`);
      
      // Normalize and tag data
      const normalized = Array.isArray(result) 
        ? result.map(item => ({
            ...item,
            subdomains: item.subdomains ?? item.count ?? 0,
            scan_type: scanType
          }))
        : [];
      
      setTrendData(normalized);
      setGraphKey(Date.now()); // Update again after data loads
      
      console.log(`📊 [${scanType}] Graph updated with ${normalized.length} points`);
    } catch (err) {
      console.error(`❌ [${scanType}] Trend fetch error:`, err);
      setTrendData([]);
    } finally {
      setTrendLoading(false);
    }
  };

  // Trigger trend fetch when scanType changes
  useEffect(() => {
    console.log(`🎯 ScanType changed to: ${scanType}`);
    void fetchTrendData();
  }, [scanType]);

  const sortedTrendData = Array.isArray(trendData)
    ? [...trendData]
        .filter(item => item.scanned_at_clean && item.subdomains !== undefined) // Filter out invalid items
        .sort(
          (a, b) =>
            new Date(a.scanned_at_clean).getTime() -
            new Date(b.scanned_at_clean).getTime()
        )
    : [];
  
  // Debug log whenever sorted data changes
  console.log(`📈 Sorted ${scanType} trend data:`, sortedTrendData.length, 'points');

  // Auto-detect on mount
  useEffect(() => {
    void autoDetectScanType();
  }, []);

  // Fetch data when scan type changes or on mount
  useEffect(() => {
    console.log(`🔄 Fetching main data for: ${scanType}`);
    void fetchData();
    
    let interval: ReturnType<typeof setInterval> | undefined;
    if (autoRefresh) {
      interval = setInterval(() => { void fetchData(); }, 30000);
    }
    
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [autoRefresh, scanType]); // Re-fetch when scan type changes

  // Filter data
  const filteredData = data;

  // Calculate statistics - handle both subfinder and knockpy formats
  const stats = {
    totalSubdomains: data.length,
    activeSubdomains: data.filter(item => {
      return item.httpx_status_code && 
             (item.httpx_status_code >= 200 && item.httpx_status_code < 600);
    }).length,
    withCertificates: data.filter(item => {
      return item.httpx_tls_probe_status || 
             item.httpx_tls_issuer_cn || 
             item.httpx_tls_not_after ||
             (item.httpx_url && item.httpx_url.includes('https://'));
    }).length,
    expiringCerts: data.filter(item => {
      if (!item.httpx_tls_not_after) return false;
      try {
        const expiryDate = new Date(item.httpx_tls_not_after);
        const now = new Date();
        const daysUntilExpiry = (expiryDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24);
        return daysUntilExpiry <= 60 && daysUntilExpiry > 0;
      } catch (e) {
        return false;
      }
    }).length
  };

  // Technology distribution
  const techDistribution: Record<string, number> = {};
  const portDistribution: Record<string, number> = {};
  
  data.forEach(item => {
    // Collect techs from many possible fields (httpx_tech, technologies, whatweb, webserver, nested httpx etc.)
    const collectTech = (t: unknown) => {
      if (!t) return;
      if (Array.isArray(t)) {
        t.forEach(x => { if (typeof x === 'string' && x.trim()) techDistribution[x.trim()] = (techDistribution[x.trim()] || 0) + 1; });
      } else if (typeof t === 'string' && t.trim()) {
        techDistribution[t.trim()] = (techDistribution[t.trim()] || 0) + 1;
      } else if (typeof t === 'object' && t !== null) {
        // if whatweb.plugins object, use its keys
        const keys = Object.keys(t as Record<string, any>);
        keys.forEach(k => { if (k && k.trim()) techDistribution[k.trim()] = (techDistribution[k.trim()] || 0) + 1; });
      }
    };

    collectTech(item.httpx_tech);
    collectTech(item.technology);
    collectTech(item.technologies);
    collectTech(item.httpx_webserver);
    collectTech(item.webserver);
    // nested httpx object
    if (item.httpx && typeof item.httpx === 'object') {
      collectTech((item.httpx as any).httpx_tech || (item.httpx as any).tech);
      collectTech((item.httpx as any).httpx_webserver || (item.httpx as any).webserver);
    }
    // whatweb plugins
    if ((item as any).whatweb && typeof (item as any).whatweb === 'object') {
      collectTech((item as any).whatweb.plugins);
    }
    
    // Extract ports
    if (item.httpx_port) {
      const port = item.httpx_port.toString();
      portDistribution[port] = (portDistribution[port] || 0) + 1;
    }
    
    if (item.httpx_url) {
      try {
        const url = new URL(item.httpx_url);
        const port = url.port || (url.protocol === 'https:' ? '443' : '80');
        portDistribution[port] = (portDistribution[port] || 0) + 1;
      } catch (e) {
        // Ignore URL parsing errors
      }
    }
  });

  const topTechnologies = Object.entries(techDistribution)
    .sort(([,a], [,b]) => b - a)
    .slice(0, 8)
    .map(([name, count], index) => ({
      name: String(name).substring(0, 30),
      count,
      color: [
        '#3b82f6', '#10b981', '#f59e0b', '#ef4444',
        '#8b5cf6', '#06b6d4', '#22c55e', '#6366f1'
      ][index % 8]
    }));

  const topPorts = Object.entries(portDistribution)
    .sort(([,a], [,b]) => b - a)
    .slice(0, 6)
    .map(([port, count]) => ({ port, count }));

  // Status code distribution
  const statusDistribution: Record<string, number> = {};
  data.forEach(item => {
    if (item.httpx_status_code) {
      const status = item.httpx_status_code.toString();
      statusDistribution[status] = (statusDistribution[status] || 0) + 1;
    }
  });

  // Certificate expiry warnings - handle both subdomain and domain fields
  const certificateWarnings = data
    .filter(item => {
      if (!item.httpx_tls_not_after) return false;
      try {
        const expiryDate = new Date(item.httpx_tls_not_after);
        const now = new Date();
        const daysUntilExpiry = (expiryDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24);
        return daysUntilExpiry <= 90 && daysUntilExpiry > 0;
      } catch (e) {
        return false;
      }
    })
    .map(item => {
      if (!item.httpx_tls_not_after) return null;
      try {
        const expiryDate = new Date(item.httpx_tls_not_after);
        const now = new Date();
        const daysUntilExpiry = Math.ceil((expiryDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24));
        return {
          subdomain: item.subdomain || 'Unknown',
          expiry: item.httpx_tls_not_after,
          daysLeft: daysUntilExpiry
        };
      } catch (e) {
        return null;
      }
    })
    .filter((item): item is {subdomain: string; expiry: string; daysLeft: number} => item !== null)
    .sort((a, b) => a.daysLeft - b.daysLeft);

  const exportData = (format: string) => {
    const dataToExport = filteredData.map(item => ({
      subdomain: item.subdomain || 'Unknown',
      ip: item.dnsx_a ? (Array.isArray(item.dnsx_a) ? item.dnsx_a.join(', ') : item.dnsx_a) : 'N/A',
      httpx_status: item.httpx_status_code || 'N/A',
      httpx_title: item.httpx_title || 'N/A',
      httpx_tech: item.httpx_tech ? (Array.isArray(item.httpx_tech) ? item.httpx_tech.join(', ') : item.httpx_tech) : 'N/A',
      webserver: item.httpx_webserver || 'N/A',
      cert_expiry: item.httpx_tls_not_after || 'N/A',
      cert_issuer: item.httpx_tls_issuer_cn || 'N/A'
    }));

    if (format === 'csv' && dataToExport.length > 0) {
      const csv = [
        Object.keys(dataToExport[0]).join(','),
        ...dataToExport.map(row => Object.values(row).map(val => `"${val}"`).join(','))
      ].join('\n');
      
      const blob = new Blob([csv], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `recon-results-${new Date().toISOString().split('T')[0]}.csv`;
      a.click();
      window.URL.revokeObjectURL(url);
    }
  };

  if (error) {
    return (
      <Layout>
        <Card className="bg-red-900/20 border-red-700">
          <CardContent className="p-6">
            <div className="flex items-center gap-3">
              <AlertTriangle className="w-6 h-6 text-red-400" />
              <div>
                <h3 className="text-lg font-semibold text-red-300">Error Loading Data</h3>
                <p className="text-red-400 mt-1">{error}</p>
                <Button onClick={() => { void fetchData(); }} className="mt-4">
                  <RefreshCw className="w-4 h-4 mr-2" />
                  Retry
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </Layout>
    );
  }

  // Empty state when no scans have been run
  if (!loading && data.length === 0) {
    return (
      <Layout>
        <Card className="bg-slate-800/50 border-blue-500 border-l-4">
          <CardContent className="p-12 text-center">
            <div className="flex flex-col items-center gap-4">
              <Search className="w-16 h-16 text-blue-400 animate-pulse" />
              <div>
                <h2 className="text-2xl font-bold bg-gradient-to-r from-blue-400 to-cyan-400 bg-clip-text text-transparent mb-2">
                  No Scan Data Available
                </h2>
                <p className="text-slate-400 text-lg mb-6">
                  Run your first subdomain scan to see statistics and insights here
                </p>
                <div className="bg-slate-700/50 rounded-lg p-6 text-left max-w-md mx-auto">
                  <h3 className="text-white font-semibold mb-3 flex items-center gap-2">
                    <Server className="w-5 h-5 text-cyan-400" />
                    How to Run a Scan:
                  </h3>
                  <ol className="text-slate-300 space-y-2 list-decimal list-inside">
                    <li>Go to the Home page</li>
                    <li>Select "Subfinder + DNSx + HTTPx" scan tool</li>
                    <li>Enter your domain (e.g., ds.study.iitm.ac.in)</li>
                    <li>Click "Start Scan"</li>
                    <li>Wait for the scan to complete</li>
                    <li>Return here to view statistics</li>
                  </ol>
                </div>
                <Button 
                  onClick={() => { window.location.href = '/'; }}
                  className="mt-6 bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-700 hover:to-cyan-700"
                >
                  <Play className="w-4 h-4 mr-2" />
                  Go to Home & Start Scanning
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </Layout>
    );
  }

  return (
    <Layout>
      {/* Header Section */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
        <div>
          <h1 className="text-4xl font-bold bg-gradient-to-r from-purple-400 to-cyan-400 bg-clip-text text-transparent">
            Scan Insights
          </h1>
          <p className="text-slate-400 mt-2">
            {lastUpdate ? `Last updated: ${lastUpdate.toLocaleString()}` : 'Loading...'}
            {loading && <span className="ml-2 animate-pulse">🔄</span>}
            <span className="ml-3 px-2 py-1 rounded text-xs bg-slate-700">
              {scanType === 'subfinder' ? '📡 Subfinder Scan' : '🔨 Knockpy Scan'}
            </span>
          </p>
        </div>
        <div className="flex gap-3 flex-wrap items-center">
          {/* Scan Type Toggle */}
          <div className="flex bg-slate-700/50 rounded-lg p-1 border border-slate-600">
            <button
              onClick={() => {
                console.log('📡 Button: Switching to Subfinder');
                setScanType('subfinder');
              }}
              className={`px-4 py-2 rounded-md transition-all font-medium ${
                scanType === 'subfinder'
                  ? 'bg-gradient-to-r from-blue-600 to-cyan-600 text-white shadow-lg shadow-blue-500/50'
                  : 'text-slate-400 hover:text-white hover:bg-slate-600'
              }`}
            >
              📡 Subfinder
            </button>
            <button
              onClick={() => {
                console.log('🔨 Button: Switching to Knockpy');
                setScanType('knockpy');
              }}
              className={`px-4 py-2 rounded-md transition-all font-medium ${
                scanType === 'knockpy'
                  ? 'bg-gradient-to-r from-purple-600 to-pink-600 text-white shadow-lg shadow-purple-500/50'
                  : 'text-slate-400 hover:text-white hover:bg-slate-600'
              }`}
            >
              🔨 Knockpy
            </button>
          </div>
          <Button onClick={() => { void fetchData(); }} disabled={loading}>
            <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
            Refresh Now
          </Button>
        </div>
      </div>

      {/* GRAPH SECTION - Clean implementation */}
      <Card 
        key={`${scanType}-graph-${graphKey}`} 
        className={`w-full bg-slate-800/50 border-l-4 shadow-md transition ${
          scanType === 'subfinder' 
            ? 'border-blue-600 hover:shadow-blue-500/20' 
            : 'border-purple-600 hover:shadow-purple-500/20'
        }`}
      >
        <CardHeader>
          <CardTitle className="text-lg font-bold flex items-center gap-2">
            {scanType === 'subfinder' ? '📡' : '🔨'}
            <span className={`bg-gradient-to-r ${
              scanType === 'subfinder' 
                ? 'from-blue-400 to-cyan-400' 
                : 'from-purple-400 to-pink-400'
            } bg-clip-text text-transparent`}>
              Daily Scan Trends - {scanType === 'subfinder' ? 'Subfinder' : 'Knockpy'}
            </span>
          </CardTitle>
          <CardDescription className="text-slate-400 mt-1">
            Subdomains discovered over time
          </CardDescription>
        </CardHeader>
        <CardContent>
          {trendLoading ? (
            <div className="h-[300px] flex items-center justify-center text-slate-400">
              <div className="text-center">
                <RefreshCw className={`w-12 h-12 mx-auto mb-3 animate-spin ${
                  scanType === 'subfinder' ? 'text-blue-400' : 'text-purple-400'
                }`} />
                <p>Loading {scanType === 'subfinder' ? 'Subfinder' : 'Knockpy'} trend data...</p>
              </div>
            </div>
          ) : sortedTrendData.length === 0 ? (
            <div className="h-[300px] flex items-center justify-center text-slate-400">
              <div className="text-center">
                <Activity className="w-12 h-12 mx-auto mb-3 opacity-50" />
                <p>No {scanType === 'subfinder' ? 'Subfinder' : 'Knockpy'} trend data available</p>
                <p className="text-sm mt-1">Run multiple {scanType} scans to see trends</p>
              </div>
            </div>
          ) : (
            <div className="h-[300px] overflow-x-auto">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={sortedTrendData}
                  onClick={(e: any) => {
                    if (e?.activePayload?.[0]?.payload?._id) {
                      const selectedScanId = e.activePayload[0].payload._id;
                      console.log(`📌 [${scanType} Graph] Selected scan_id:`, selectedScanId);
                      void fetchData(selectedScanId);
                    }
                  }}
                  margin={{ top: 10, right: 10, left: 10, bottom: 10 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                  <XAxis
                    dataKey="scanned_at_clean"
                    stroke="#94a3b8"
                    tickFormatter={(value) => {
                      try {
                        return new Date(value).toLocaleDateString("en-IN", {
                          day: "2-digit",
                          month: "short",
                        });
                      } catch {
                        return String(value);
                      }
                    }}
                    tick={{ fill: "#cbd5e1", fontSize: 12 }}
                  />
                  <YAxis 
                    stroke="#94a3b8" 
                    tick={{ fill: "#cbd5e1", fontSize: 12 }}
                    label={{
                      value: "Subdomains",
                      angle: -90,
                      position: "insideLeft",
                      fill: "#cbd5e1",
                      fontSize: 13
                    }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "rgba(15, 23, 42, 0.95)",
                      border: "1px solid rgba(148, 163, 184, 0.3)",
                      borderRadius: "8px",
                      padding: "12px"
                    }}
                    labelStyle={{ color: "#e2e8f0", fontWeight: "600", marginBottom: "4px" }}
                    itemStyle={{ 
                      color: scanType === 'subfinder' ? '#60a5fa' : '#c084fc',
                      fontSize: "14px"
                    }}
                    formatter={(value: any) => {
                      const numValue = Number(value);
                      return [isNaN(numValue) ? 0 : numValue, 'Subdomains'];
                    }}
                    labelFormatter={(label: string) => {
                      try {
                        const cleaned = String(label).replace(/\+\d{2}:\d{2}$/, '');
                        return `Scanned: ${new Date(cleaned).toLocaleString("en-IN")}`;
                      } catch {
                        return `Scanned: ${label}`;
                      }
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="subdomains"
                    stroke={scanType === 'subfinder' ? '#3b82f6' : '#a855f7'}
                    strokeWidth={3}
                    dot={{ 
                      fill: scanType === 'subfinder' ? '#3b82f6' : '#a855f7', 
                      r: 5,
                      strokeWidth: 2,
                      stroke: '#0f172a'
                    }}
                    activeDot={{ 
                      r: 7, 
                      fill: scanType === 'subfinder' ? '#60a5fa' : '#c084fc',
                      strokeWidth: 3,
                      stroke: '#fff'
                    }}
                    name="Subdomains"
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card className="bg-slate-800/50 border-l-4 border-sky-400 shadow-md hover:shadow-sky-400/30 transition">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-semibold text-blue-200">Total Subdomains</CardTitle>
            <Globe className="h-4 w-4 text-blue-300" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">{stats.totalSubdomains.toLocaleString()}</div>
            <p className="text-xs text-blue-300">Discovered subdomains</p>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/50 border-l-4 border-emerald-400 border-emerald-700 shadow-md hover:shadow-emerald-400/30 transition">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-semibold text-green-300">Active Subdomains</CardTitle>
            <Activity className="h-4 w-4 text-green-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">{stats.activeSubdomains.toLocaleString()}</div>
            <p className="text-xs text-green-400">
              {stats.totalSubdomains > 0 ? Math.round((stats.activeSubdomains / stats.totalSubdomains) * 100) : 0}% response rate
            </p>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/50 border-l-4 border-cyan-400 border-cyan-700 shadow-md hover:shadow-cyan-400/30 transition">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-semibold text-cyan-300">TLS Certificates</CardTitle>
            <Shield className="h-4 w-4 text-cyan-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">{stats.withCertificates}</div>
            <p className="text-xs text-cyan-400">SSL/TLS enabled</p>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/50 border-l-4 border-yellow-500 border-slate-700 shadow-md hover:shadow-yellow-500/20 transition">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-semibold text-yellow-300">Expiring Certificates</CardTitle>
            <Clock className="h-4 w-4 text-yellow-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-white">{stats.expiringCerts}</div>
            <p className="text-xs text-yellow-400">Within 60 days</p>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Technology Distribution */}
        <Card className="bg-slate-800/50 border-l-4 border-blue-500 border-slate-700 shadow-md hover:shadow-blue-500/20 transition">
          <CardHeader>
            <CardTitle className="text-lg font-bold flex items-center gap-2">
              <Code className="w-5 h-5 text-blue-400 drop-shadow" />
              <span className="bg-gradient-to-r from-blue-400 via-purple-400 to-cyan-400 bg-clip-text text-transparent animate-gradient">
                Technology Distribution
              </span>
            </CardTitle>
            <CardDescription className="text-slate-400 mt-1">
              Detected technologies across subdomains
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[300px] space-y-3 overflow-y-auto pr-1 scrollbar-thin scrollbar-thumb-slate-600 scrollbar-track-transparent">
              {topTechnologies.map((tech, index) => (
                <div key={index} className="flex items-center justify-between p-3 bg-slate-700/40 rounded-lg hover:bg-slate-700/60 transition">
                  <div className="flex items-center gap-3">
                    <div
                      className="w-4 h-4 rounded-full shadow"
                      style={{ backgroundColor: tech.color }}
                    />
                    <span className="text-slate-200 font-medium">{tech.name}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="w-24 bg-slate-600 rounded-full h-2">
                      <div
                        className="h-2 rounded-full transition-all duration-300"
                        style={{
                          backgroundColor: tech.color,
                          width: `${topTechnologies.length > 0
                            ? (tech.count / Math.max(...topTechnologies.map(t => t.count))) * 100
                            : 0}%`
                        }}
                      />
                    </div>
                    <span className="text-slate-300 text-sm font-mono w-8 text-right">{tech.count}</span>
                  </div>
                </div>
              ))}
              {topTechnologies.length === 0 && (
                <div className="text-center text-slate-400 py-8">
                  No technology data available
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Port Distribution */}
        <Card className="bg-slate-800/50 border-l-4 border-green-800 border-slate-700 shadow-md hover:shadow-green-500/20 transition">
          <CardHeader>
            <CardTitle className="text-lg font-bold bg-gradient-to-r from-green-400 via-emerald-400 to-lime-400 bg-clip-text text-transparent animate-gradient">
              Port Distribution
            </CardTitle>
            <CardDescription className="text-slate-400 mt-1">
              Most common open ports
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-[300px] space-y-3 overflow-y-auto pr-1 scrollbar-thin scrollbar-thumb-slate-600 scrollbar-track-transparent">
              {topPorts.map((port, index) => (
                <div key={index} className="flex items-center justify-between p-3 bg-slate-700/40 rounded-lg hover:bg-slate-700/60 transition">
                  <div className="flex items-center gap-3">
                    <div className="w-4 h-4 rounded-full bg-green-500 shadow" />
                    <span className="text-slate-200 font-medium font-mono">Port {port.port}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="w-24 bg-slate-600 rounded-full h-2">
                      <div
                        className="h-2 rounded-full bg-green-500 transition-all duration-300"
                        style={{
                          width: `${topPorts.length > 0
                            ? (port.count / Math.max(...topPorts.map(p => p.count))) * 100
                            : 0}%`
                        }}
                      />
                    </div>
                    <span className="text-slate-300 text-sm font-mono w-8 text-right">{port.count}</span>
                  </div>
                </div>
              ))}
              {topPorts.length === 0 && (
                <div className="text-center text-slate-400 py-8">
                  No port data available
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {certificateWarnings.length > 0 && (
        <Card className="bg-slate-800/50 border-l-4 border-blue-500 border-slate-700 shadow-md hover:shadow-blue-500/20 transition">
          <CardHeader>
            <CardTitle className="text-lg font-bold flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-yellow-400 animate-pulse" />
              <span className="bg-gradient-to-r from-yellow-400 via-orange-400 to-red-400 bg-clip-text text-transparent">
                Certificate Expiry Warnings
              </span>
            </CardTitle>
            <CardDescription className="text-slate-400 mt-1">
              Certificates expiring within 90 days
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2 max-h-[320px] overflow-y-auto pr-1 scrollbar-thin scrollbar-thumb-slate-600 scrollbar-track-transparent">
              {certificateWarnings.slice(0, 100).map((cert, index) => {
                const severityClass =
                  cert.daysLeft <= 7
                    ? 'bg-red-900 text-red-300 ring-red-500/30'
                    : cert.daysLeft <= 30
                    ? 'bg-yellow-900 text-yellow-300 ring-yellow-400/20'
                    : 'bg-blue-900 text-blue-300 ring-blue-500/20';

                return (
                  <div
                    key={index}
                    className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg hover:bg-slate-700/70 transition"
                  >
                    <span className="text-blue-400 font-mono truncate max-w-[250px] sm:max-w-[300px]">{cert.subdomain}</span>
                    <div className="flex items-center gap-3">
                      <span className="text-slate-300 font-mono text-sm">
                        {new Date(cert.expiry).toLocaleDateString()}
                      </span>
                      <span
                        className={`px-2 py-1 rounded-full text-xs font-semibold ring-1 ${severityClass}`}
                      >
                        {cert.daysLeft} days
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}

      <Card className="bg-slate-800/50 border-slate-700 border-l-4 border-gradient-to-b from-purple-500 to-pink-500">
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle className="text-lg font-bold bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
              Subdomain Results
            </CardTitle>
            <CardDescription className="text-slate-400">
              {filteredData.length} subdomains found
            </CardDescription>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => exportData('csv')}>
              <Download className="w-4 h-4 mr-2" />
              Export CSV
            </Button>
          </div>
        </CardHeader>

        <CardContent>
          <div className="max-h-96 overflow-y-auto scrollbar-thin scrollbar-thumb-slate-600 scrollbar-track-transparent">
            <Table className="table-fixed w-full">
              <TableHeader className="sticky top-0 bg-slate-800/70 backdrop-blur border-b border-slate-700 z-10">
                <TableRow>
                  <TableHead className="text-slate-300 w-1/5">Subdomain</TableHead>
                  <TableHead className="text-slate-300 w-1/6">IP Address</TableHead>
                  <TableHead className="text-slate-300 w-1/12">Status</TableHead>
                  <TableHead className="text-slate-300 w-1/5">Title</TableHead>
                  <TableHead className="text-slate-300 w-1/5">Technologies</TableHead>
                  <TableHead className="text-slate-300 w-1/12">TLS</TableHead>
                </TableRow>
              </TableHeader>

              <TableBody>
                {filteredData.slice(0, 50).map((item, index) => {
                  const ips = item.dnsx_a ? 
                    (Array.isArray(item.dnsx_a) ? item.dnsx_a.slice(0, 2).join(', ') : item.dnsx_a) :
                    (item.dnsx_host ? item.dnsx_host : 'N/A');
                  
                  const title = item.httpx_title || item.title || 'N/A';
                  
                  
                  // Improved tech fallback: check multiple fields
                  const resolveTechShort = () => {
                    const seen = new Set<string>();
                    const add = (v: unknown) => {
                      if (!v) return;
                      if (Array.isArray(v)) return v.forEach(x => { if (typeof x === 'string' && x.trim()) seen.add(x.trim()); });
                      if (typeof v === 'string' && v.trim()) return seen.add(v.trim());
                      if (typeof v === 'object' && v !== null) return Object.keys(v).forEach(k => { if (k && k.trim()) seen.add(k.trim()); });
                    };

                    add(item.httpx_tech);
                    add((item as any).technology);
                    add((item as any).technologies);
                    add(item.httpx_webserver);
                    add((item as any).webserver);
                    if ((item as any).httpx && typeof (item as any).httpx === 'object') {
                      add(((item as any).httpx as any).httpx_tech);
                      add(((item as any).httpx as any).httpx_webserver);
                    }
                    if ((item as any).whatweb && typeof (item as any).whatweb === 'object') add((item as any).whatweb.plugins);

                    const arr = Array.from(seen);
                    if (arr.length === 0) return 'N/A';
                    return arr.slice(0, 2).join(', ');
                  };
                  const techsDisplay = resolveTechShort();
                  
                  const statusCode = item.httpx_status_code || item.status_code || 'N/A';
                  
                  const hasTLS = item.httpx_tls_probe_status || 
                                (item.httpx_url && item.httpx_url.includes('https://')) ||
                                item.httpx_tls_issuer_cn;
                  
                  return (
                    <TableRow key={index} className="border-slate-700 hover:bg-slate-700/50 transition">
                      <TableCell className="text-blue-400 font-mono text-sm truncate max-w-[200px]">
                        {item.subdomain || 'Unknown'}
                      </TableCell>
                      <TableCell className="text-slate-300 font-mono text-sm">
                        {ips}
                      </TableCell>
                      <TableCell>
                        {statusCode !== 'N/A' ? (
                          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                            typeof statusCode === 'number' && statusCode >= 200 && statusCode < 300
                              ? 'bg-green-900 text-green-300'
                              : typeof statusCode === 'number' && statusCode >= 300 && statusCode < 400
                              ? 'bg-yellow-900 text-yellow-300'
                              : typeof statusCode === 'number' && statusCode >= 400 && statusCode < 500
                              ? 'bg-orange-900 text-orange-300'
                              : 'bg-red-900 text-red-300'
                          }`}>
                            {statusCode}
                          </span>
                        ) : (
                          <span className="text-slate-500 text-xs">No response</span>
                        )}
                      </TableCell>
                      <TableCell className="text-slate-300 text-sm max-w-[220px] truncate">
                        {title}
                      </TableCell>
                      <TableCell className="text-slate-300 text-sm truncate">
                        {techsDisplay}
                      </TableCell>
                      <TableCell>
                        {hasTLS ? (
                          <span className="text-green-400 font-bold">✓</span>
                        ) : (
                          <span className="text-slate-500">✗</span>
                        )}
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </div>

          {filteredData.length > 50 && (
            <div className="mt-4 text-center text-slate-400 text-sm">
              Showing first 50 results of {filteredData.length} total
            </div>
          )}
        </CardContent>
      </Card>

      {/* Recent Scan JSON Viewer */}
      <Card className="bg-slate-800/50 border-slate-700 border-l-4 border-emerald-500">
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle className="text-lg font-bold text-emerald-400">Recent Scan JSON Data</CardTitle>
            <CardDescription className="text-slate-400 mt-1">
              Complete scan data in JSON format with download option
            </CardDescription>
          </div>
          <div className="flex gap-2">
            <Button 
              onClick={async () => {
                try {
                  const res = await fetch(`http://localhost:5000/recent-scan-json?scan_type=${scanType}&limit=1`, {
                    credentials: 'include'
                  });
                  if (!res.ok) throw new Error('Failed to fetch');
                  const jsonData = await res.json();
                  
                  // Download as JSON file
                  const blob = new Blob([JSON.stringify(jsonData, null, 2)], { type: 'application/json' });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = `scan-${scanType}-${new Date().toISOString().split('T')[0]}.json`;
                  document.body.appendChild(a);
                  a.click();
                  document.body.removeChild(a);
                  URL.revokeObjectURL(url);
                } catch (err) {
                  console.error('Download failed:', err);
                }
              }}
              className="bg-emerald-600 hover:bg-emerald-700"
            >
              <Download className="w-4 h-4 mr-2" />
              Download JSON
            </Button>
            <Button 
              onClick={async () => {
                try {
                  const res = await fetch(`http://localhost:5000/recent-scan-json?scan_type=${scanType}&limit=1`, {
                    credentials: 'include'
                  });
                  if (!res.ok) throw new Error('Failed to fetch');
                  const jsonData = await res.json();
                  setScanJsonData(jsonData);
                } catch (err) {
                  console.error('Fetch failed:', err);
                  setScanJsonData(null);
                }
              }}
              className="bg-blue-600 hover:bg-blue-700"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              Load Latest
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {scanJsonData ? (
            <div className="bg-slate-900 rounded-lg p-4 max-h-[600px] overflow-auto">
              <pre className="text-xs text-green-400 font-mono whitespace-pre-wrap break-words">
                {JSON.stringify(scanJsonData, null, 2)}
              </pre>
            </div>
          ) : (
            <div className="text-center py-12 text-slate-400">
              <FileJson className="w-16 h-16 mx-auto mb-4 opacity-50" />
              <p className="text-lg">No JSON data loaded</p>
              <p className="text-sm mt-2">Click "Load Latest" to view recent scan data</p>
            </div>
          )}
        </CardContent>
      </Card>
    </Layout>
  );
}
