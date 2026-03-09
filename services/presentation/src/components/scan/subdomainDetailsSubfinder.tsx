
import { useEffect,useState } from 'react';
import 'leaflet/dist/leaflet.css';
import { useRef } from 'react';
import { RefreshCw } from "lucide-react";
import FFUFResultSection from './DirectoryTree';
import SubfinderPDFDownloadButton from './PDFDownloadSubfinder';
import { 
  X, 
  Globe, 
  Shield, 
  Server, 
  AlertTriangle, 
  Clock, 
  CheckCircle2, 
  AlertCircle, 
  XCircle, 
  Circle, 
  CircleDot, 
  CircleDashed 
} from 'lucide-react';
import { ShieldCheck, Link2, Info, Wrench, BookOpen, ChevronDown, ChevronUp } from 'lucide-react';
import type { SubdomainSubfinder} from '../../types/subdomain';
import { API_CONFIG } from '../../config/api';

interface SubdomainDetailsSubfinderProps {
  subdomain: SubdomainSubfinder;
  onClose: () => void;
}
  const latitude = 51.5074;
  const longitude = -0.1278;

  
export default function SubdomainDetails({ subdomain, onClose }: SubdomainDetailsSubfinderProps) {
  const [isOpen, setIsOpen] = useState(false);
  const mapContainer = useRef<HTMLDivElement | null>(null);
  const mapInstance = useRef<any>(null);
  
  useEffect(() => {
    document.body.classList.add('modal-open');
    return () => document.body.classList.remove('modal-open');
  }, []);

  const getStatusIcon = (status: number | undefined) => {
    if (!status) return <Circle className="text-gray-500" size={20} />;
    if (status >= 200 && status < 300) return <CheckCircle2 className="text-green-500" size={20} />;
    if (status >= 300 && status < 400) return <AlertCircle className="text-yellow-500" size={20} />;
    return <XCircle className="text-red-500" size={20} />;
  };



  const getSSLStatus = () => {
    if (subdomain.cert?.[0]) {
      return (
        <span className="flex items-center gap-1">
          <Shield className="text-green-500" size={16} />
          <span className="text-green-500">Secure</span>
        </span>
      );
    }
    return (
      <span className="flex items-center gap-1">
        <Shield className="text-red-500" size={16} />
        <span className="text-red-500">Insecure</span>
      </span>
    );
  };
  const [loading, setLoading] = useState(false);
  const [dirBruteLoading, setDirBruteLoading] = useState(false);
  const [ffufResults, setFfufResults] = useState<any[]>([]);
  const [nucleiLoading, setNucleiLoading] = useState(false);
  const [nucleiVulns, setNucleiVulns] = useState<any[]>([]);
  const [nucleiCves, setNucleiCves] = useState<string[]>([]);

  // Lookup helper: try multiple possible paths for the same logical field
  const lookupField = (paths: string[]) => {
    for (const p of paths) {
      const parts = p.split('.');
      let cur: any = subdomain as any;
      let ok = true;
      for (const part of parts) {
        if (cur && Object.prototype.hasOwnProperty.call(cur, part)) {
          cur = cur[part];
        } else {
          ok = false;
          break;
        }
      }
      if (ok && cur !== undefined && cur !== null) return cur;
    }
    return undefined;
  };

const handleDirBruteClick = async () => {
  setDirBruteLoading(true);
  try {
    const response = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.scanFfuf}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: 'include',
      body: JSON.stringify({
        subdomain: subdomain.subdomain,
      }),
    });

    if (!response.ok) {
      console.error("FFUF scan failed:", response.status);
      return;
    }
    const data = await response.json();
    console.log("FFUF scan response:", data);
    setFfufResults(data.ffuf?.results || data.ffuf_results || []);
  } catch (error) {
    console.error("Directory Bruteforce Error:", error);
  } finally {
    setDirBruteLoading(false);
  }
};

const handleNucleiScan = async () => {
  setNucleiLoading(true);
  try {
    const response = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.scanNuclei}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: 'include',
      body: JSON.stringify({ subdomain: subdomain.subdomain }),
    });
    if (!response.ok) {
      console.error("Nuclei scan failed:", response.status);
      return;
    }
    const data = await response.json();
    console.log("Nuclei scan response:", data);
    if (Array.isArray(data.vulnerabilities) && data.vulnerabilities.length > 0) {
      setNucleiVulns(data.vulnerabilities);
    }
    if (Array.isArray(data.cves) && data.cves.length > 0) {
      setNucleiCves(data.cves);
    }
  } catch (error) {
    console.error("Nuclei CVE Scan Error:", error);
  } finally {
    setNucleiLoading(false);
  }
};

  const handleClick = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.scanSubdomainSubfinder}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
         body: JSON.stringify({ subdomain: subdomain.subdomain }),
      });

      const data = await response.json();
      console.log("Scan response:", data);
      
      // Update ports after scan completes
      if (data.nmap?.open_ports) {
        setPorts(data.nmap.open_ports);
      }
    } catch (error) {
      console.error("Error:", error);
    } finally {
      setLoading(false);
    }
  };

  
const getStatusBadge = (status?: number | null) => {
  if (typeof status !== "number" || isNaN(status)) {
    return (
      <span className="inline-flex items-center px-3 py-0.5 rounded-full text-xs font-semibold bg-zinc-700 text-zinc-300 border border-zinc-500 shadow-inner">
        N/A
      </span>
    );
  }

  let color: "green" | "yellow" | "red" = "red";

  if (status >= 200 && status < 300) {
    color = "green";
  } else if (status >= 300 && status < 400) {
    color = "yellow";
  }

  const colors = {
    green: "bg-emerald-600 text-emerald-100 border-emerald-500",
    yellow: "bg-yellow-500 text-yellow-50 border-yellow-400",
    red: "bg-rose-600 text-rose-100 border-rose-500",
  };

  return (
    <span
      className={`inline-flex items-center px-3 py-0.5 rounded-full text-xs font-semibold border shadow-inner ${colors[color]}`}
    >
      {status}
    </span>
  );
};


  const [ports, setPorts] = useState(() => {
    // Read ports from multiple sources
    if (subdomain.nmap?.open_ports?.length) return subdomain.nmap.open_ports;
    if (Array.isArray(subdomain.open_ports) && subdomain.open_ports.length) return subdomain.open_ports;
    if (Array.isArray(subdomain.ports) && subdomain.ports.length) {
      return subdomain.ports.map(p => typeof p === 'number' ? p : p.port).filter(Boolean);
    }
    return [];
  });

  // Port details for service names
  const portDetails = Array.isArray(subdomain.ports) ? subdomain.ports : [];

  // ✅ On mount: if no open_ports, fetch once from DB
  useEffect(() => {
    const existing = subdomain.nmap?.open_ports || subdomain.open_ports || [];
    if (!existing.length) {
      fetchPorts();
    } else {
      setPorts(existing);
    }
  }, [subdomain]);
  useEffect(() => {
  // Check multiple possible sources for FFUF results
  const existingFfuf = subdomain.ffuf?.results || (subdomain as any).ffuf_results || [];
  if (!existingFfuf.length) {
    fetchFfufResults();
  } else {
    setFfufResults(existingFfuf);
  }
}, [subdomain]);


const fetchFfufResults = async () => {
  try {
    const res = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.getFfufSubfinder}?subdomain=${subdomain.subdomain}`);
    const data = await res.json();
    setFfufResults(data.ffuf?.results || data.ffuf_results || []);
  } catch (err) {
    console.error("Error fetching FFUF results:", err);
  }
};


  const fetchPorts = async () => {
    try {
      const res = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.getPortsSubfinder}?subdomain=${subdomain.subdomain}`);
      const data = await res.json();
      const fetched = data.open_ports || data.nmap?.open_ports || [];
      if (fetched.length) setPorts(fetched);
    } catch (err) {
      console.error("Error fetching ports:", err);
    }
  };
 

  const [refreshing, setRefreshing] = useState(false);

const refreshPorts = async () => {
  setRefreshing(true);
  try {
    await fetchPorts(); // or your fetch logic
  } catch (err) {
    console.error("Error refreshing:", err);
  } finally {
    setRefreshing(false);
  }
};



const [location, setLocation] = useState<{ lat: number; lng: number } | null>(null);
const [expandedAlerts, setExpandedAlerts] = useState<Record<number, boolean>>({});
  // ✅ Fetch Lat/Lng from first IP
  useEffect(() => {
    const firstIP = subdomain.dnsx_a?.[0];
    if (firstIP) {
      const getLatLngFromIP = async (ip: string) => {
  try {
    const response = await fetch(`http://ip-api.com/json/${ip}`);
    const data = await response.json();
    const lat = data.lat;
    const lng = data.lon; // Note: ip-api uses 'lon' not 'lng'
    setLocation({ lat, lng });
  } catch (error) {
    console.error("Error fetching location:", error);
  }
};

      getLatLngFromIP(firstIP);
    }
  }, [subdomain]);

    // ✅ Initialize Map when location is available
  useEffect(() => {
    if (location && mapContainer.current && !mapInstance.current) {
      import('leaflet').then((L) => {
        if (!mapContainer.current || mapInstance.current) return;
        const map = L.map(mapContainer.current).setView([location.lat, location.lng], 8);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
          attribution: '&copy; OpenStreetMap contributors',
        }).addTo(map);
        L.marker([location.lat, location.lng]).addTo(map);
        mapInstance.current = map;
      });
    }
    return () => {
      if (mapInstance.current) {
        mapInstance.current.remove();
        mapInstance.current = null;
      }
    };
  }, [location]);

  

  return (
    <div className="modal-overlay " onClick={onClose}>
      <div className="modal-panel " onClick={e => e.stopPropagation()}>
        
<div className="modal-header flex items-center justify-between gap-4">
  {/* Domain name and Visit button group */}
  <div className="flex items-center gap-4 flex-grow overflow-hidden">
    <h2 className="modal-title font-mono text-2xl tracking-wider truncate">
      <span className="text-primary-70">&gt;</span> {subdomain.subdomain}
    </h2>
    <a
      href={`http://${subdomain.subdomain}`}
      target="_blank"
      rel="noopener noreferrer"
      className="text-base px-4 py-1.5 rounded-full bg-primary/10 border border-primary/20 text-primary font-semibold hover:bg-primary/20 transition shrink-0"
    >
      Visit
    </a>
  </div>

  {/* Action buttons */}
  <div className="flex items-center gap-2 shrink-0">
    <button
      onClick={handleClick}
      disabled={loading}
      className={`text-base px-4 py-1.5 rounded-full border text-indigo-400 transition shrink-0
        ${loading 
          ? "bg-indigo-500/30 border-indigo-500/50 cursor-not-allowed" 
          : "bg-indigo-500/10 border-indigo-500/30 hover:bg-indigo-500/20"
        }`}
    >
      {loading ? (
        <span className="flex items-center gap-2">
          <svg
            className="animate-spin h-4 w-4 text-indigo-400"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            ></circle>
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8v8H4z"
            ></path>
          </svg>
          Running...
        </span>
      ) : (
        "Run Nmap"
      )}
    </button>
      {/* Directory Bruteforce Button */}
  <button
    onClick={handleDirBruteClick}
    disabled={dirBruteLoading}
    className={`text-base px-4 py-1.5 rounded-full border text-green-500 transition shrink-0
      ${dirBruteLoading 
        ? "bg-green-500/30 border-green-500/50 cursor-not-allowed" 
        : "bg-green-500/10 border-green-500/30 hover:bg-green-500/20"
      }`}
  >
    {dirBruteLoading ? (
      <span className="flex items-center gap-2">
        <svg
          className="animate-spin h-4 w-4 text-green-500"
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
        >
          <circle
            className="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            strokeWidth="4"
          ></circle>
          <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8v8H4z"
          ></path>
        </svg>
        Scanning...
      </span>
    ) : (
      "Directory Bruteforce"
    )}
  </button>
    

    <SubfinderPDFDownloadButton subdomain={subdomain} />
  </div>

  {/* Close button */}
  <button className="modal-close shrink-0" onClick={onClose}>
    <X size={24} />
  </button>
</div>

  

        <div className="modal-content">

          <div className="modal-section">
            {/* <h3 className="modal-section-title text-green-500 text-xl font-bold">Basic Information</h3> */}
            <h3 className="modal-section-title text-green-500 text-xl font-bold ">
  &gt;&gt; Basic Information
</h3>


            <div className="modal-section-content">
              <div className="grid grid-cols-2 gap-4">
                <div className="modal-grid-item">
                  {/* <div className="modal-grid-label">Domain</div> */}
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Domain</div>

                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    <Globe className="text-primary-50" size={16} />
                    {subdomain.subdomain}
                  </div>
                </div>
                <div className="modal-grid-item">
                  {/* <div className="modal-grid-label">IP Addresses</div> */}
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">IP Address</div>
                    
                  <div className="modal-grid-value text-primary flex flex-wrap gap-2">
                   {/* {subdomain.httpx_a?.length > 0 ? (
                subdomain.httpx_a.map((ip, idx) => (
                  <span
                    key={idx}
                    className="px-3 py-1 bg-purple-500/20 text-purple-200 border border-purple-500/30 rounded-full text-xs cursor-pointer"
                    
                  >
                    {ip}
                  </span>
                ))
              ) : (
                <span className="text-gray-400 text-sm">No IPs found</span>
              )} */}
              {Array.isArray(subdomain.dnsx_a) && subdomain.dnsx_a.length > 0 ? (
  <div className="flex flex-wrap gap-2">
    {subdomain.dnsx_a.map((ip, index) => (
      <span
        key={index}
        className="px-3 py-1 text-xs rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30 break-all"
      >
        {ip}
      </span>
    ))}
  </div>
) : (
  <span className="text-xs text-red-400 italic">No IPs found</span>
)}

                  </div>
                </div>
              </div>
            </div>
          </div>
          <div className="modal-section">
      <h3 className="modal-section-title text-green-500 text-xl font-bold">&gt;&gt; IP-Based Location</h3>
      <div className="modal-section-content">
        <div className="modal-grid-item">
          <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Location</div>
          
          {/* ✅ Display Location Text - PROMINENT */}
          <div className="modal-grid-value text-primary mb-4">
            {subdomain.location?.city && subdomain.location?.country ? (
              <div className="bg-gradient-to-r from-cyan-900/50 to-blue-900/50 border border-cyan-500/50 rounded-lg p-4 mb-4">
                <div className="flex flex-col gap-1">
                  <span className="text-2xl font-bold text-cyan-300">
                    📍 {subdomain.location.city}, {subdomain.location.country}
                  </span>
                  <span className="text-sm text-gray-300">
                    IP Address: {subdomain.location.ip}
                  </span>
                  {subdomain.location.latitude && subdomain.location.longitude && (
                    <span className="text-xs text-gray-400">
                      Coordinates: {subdomain.location.latitude.toFixed(4)}, {subdomain.location.longitude.toFixed(4)}
                    </span>
                  )}
                </div>
              </div>
            ) : subdomain.location?.ip ? (
              <div className="bg-gray-900/50 border border-gray-700 rounded-lg p-4 mb-4">
                <span className="text-yellow-400">⚠️ IP Only: {subdomain.location.ip}</span>
                <span className="text-xs text-gray-400 ml-2\">(City/Country data not available)</span>
              </div>
            ) : (
              <div className="bg-red-900/20 border border-red-700 rounded-lg p-4 mb-4">
                <span className="text-red-400\">❌ Location data not available</span>
              </div>
            )}
          </div>
          
          {/* ✅ Map Container */}
          <div
            ref={mapContainer}
            className="rounded border border-[#00FFFF] overflow-hidden"
            style={{ height: "200px", width: "100%" }}
          />
        </div>
      </div>
    </div>

   <div className="modal-section">
      <h3 className="modal-section-title text-green-500 text-xl font-bold">
        &gt;&gt; Open Ports
      </h3>

      <div className="modal-section-content">
        <div className="grid grid-cols-2 gap-4">
          <div className="modal-grid-item col-span-2">
            <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">
              Ports
            </div>

            <div className="modal-grid-value text-primary flex flex-wrap gap-2">
              {ports.length > 0 ? (
                ports.map((port) => {
                  const detail = portDetails.find((p: any) => p.port === port);
                  return (
                    <span
                      key={port}
                      className="px-2 py-1 bg-[#00FFFF]/10 border border-[#00FFFF] rounded text-[#00FFFF] text-sm flex items-center gap-1"
                    >
                      {port}
                      {detail?.service && <span className="text-gray-400 text-xs">({detail.service})</span>}
                      {detail?.source === 'httpx' && <span className="text-yellow-500 text-[10px]" title="Inferred from HTTP response">⚡</span>}
                    </span>
                  );
                })
              ) : (
                <span className="text-primary-50">
                  No Open Ports found
                </span>
              )}
            </div>

            {/* OS Guess & TTL */}
            {(subdomain.os_guess || subdomain.ttl) && (
              <div className="flex gap-4 mt-2">
                {subdomain.os_guess && (
                  <span className="text-xs text-gray-300">OS: <span className="text-cyan-300">{subdomain.os_guess}</span></span>
                )}
                {subdomain.ttl && (
                  <span className="text-xs text-gray-300">TTL: <span className="text-cyan-300">{subdomain.ttl}</span></span>
                )}
              </div>
            )}

            
          </div>
        </div>
      </div>
    </div>
            <div className="modal-section">
            <h3 className="modal-section-title text-green-500 text-xl font-bold">&gt;&gt; HTTP Status</h3>
            <div className="modal-section-content">
              <div className="grid grid-cols-2 gap-4">
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">HTTP Status</div>
                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    {getStatusIcon(subdomain.httpx_status_code)}
                    {getStatusBadge(subdomain.httpx_status_code)}
                    <span className="text-primary-50">{subdomain.httpx_webserver || (subdomain.response_headers as any)?.server || (subdomain.response_headers as any)?.Server || ''}</span>
                  </div>
                </div>
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono ">
  HTTPS Status
</div>

                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    {(subdomain.httpx_tls_probe_status || subdomain.httpx_tls_version || subdomain.httpx_tls_subject_cn || subdomain.ssl_certificate?.subject_cn) ? (
                      <>
                        {getStatusIcon(subdomain.httpx_status_code)}
                        {getStatusBadge(subdomain.httpx_status_code)}
                        <span className="text-primary-50">{subdomain.httpx_webserver || ''}</span>
                        <span className="text-xs text-green-400 ml-1">({subdomain.httpx_tls_version || subdomain.ssl_certificate?.version || 'TLS'})</span>
                      </>
                    ) : (
                      <span className="text-gray-400 text-sm">No HTTPS / TLS not available</span>
                    )}
                  </div>
                </div>
                {subdomain.httpx_content_length != null && (
                  <div className="modal-grid-item">
                    <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Content Length</div>
                    <div className="modal-grid-value text-primary">
                      {subdomain.httpx_content_length > 0 
                        ? `${subdomain.httpx_content_length.toLocaleString()} bytes`
                        : <span className="text-gray-400">0 bytes (empty response or redirect)</span>}
                    </div>
                  </div>
                )}
                {subdomain.httpx_url && (
                  <div className="modal-grid-item">
                    <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">URL</div>
                    <div className="modal-grid-value text-primary font-mono text-sm break-all">{subdomain.httpx_url}</div>
                  </div>
                )}
                {subdomain.httpx_cname && (
                  <div className="modal-grid-item">
                    <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">CNAME</div>
                    <div className="modal-grid-value text-primary">{Array.isArray(subdomain.httpx_cname) ? subdomain.httpx_cname.join(', ') : subdomain.httpx_cname}</div>
                  </div>
                )}
                {subdomain.cdn && (
                  <div className="modal-grid-item">
                    <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">CDN</div>
                    <div className="modal-grid-value text-cyan-300">CDN Detected</div>
                  </div>
                )}
              </div>
            </div>
          </div>
           
<h3 className="modal-section-title text-green-500 text-xl font-bold">
  &gt;&gt; DNSX Information
</h3>

<div className="modal-section-content">
  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">

    {/* Host */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Host</div>
      <div className="modal-grid-value text-primary">{subdomain.dnsx_host || subdomain.subdomain}</div>
    </div>

    {/* Status Code — only show if available */}
    {subdomain.dnsx_status_code && (
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Status Code</div>
      <div className="modal-grid-value text-primary">{subdomain.dnsx_status_code}</div>
    </div>
    )}

    {/* TTL — only show if available */}
    {subdomain.dnsx_ttl != null && (
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">TTL</div>
      <div className="modal-grid-value text-primary">{subdomain.dnsx_ttl}</div>
    </div>
    )}

    {/* Resolvers */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Resolvers</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-2">
        {Array.isArray(subdomain.dnsx_resolver) && subdomain.dnsx_resolver.length > 0 ? (
          subdomain.dnsx_resolver.map((resolver, idx) => (
            <span
              key={idx}
              className="px-3 py-1 bg-purple-500/20 text-purple-200 border border-purple-500/30 rounded-full text-xs"
            >
              {resolver}
            </span>
          ))
        ) : (
          <span className="text-gray-400 text-sm">N/A</span>
        )}
      </div>
    </div>

    {/* A Records */}
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">A Records</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-2">
        {Array.isArray(subdomain.dnsx_a) && subdomain.dnsx_a.length > 0 ? (
          subdomain.dnsx_a.map((ip, idx) => (
            <span
              key={idx}
              className="px-3 py-1 bg-indigo-500/20 text-indigo-200 border border-indigo-500/30 rounded-full text-xs"
            >
              {ip}
            </span>
          ))
        ) : (
          <span className="text-gray-400 text-sm">N/A</span>
        )}
      </div>
    </div>

    {/* Raw DNS Lines — only show if available */}
    {(() => {
      const rawLines = subdomain.dnsx_raw_resp?.all || subdomain.dnsx_all || [];
      if (Array.isArray(rawLines) && rawLines.length > 0) {
        return (
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Raw DNS Lines</div>
      <div className="modal-grid-value text-primary">
              <div className="flex flex-col gap-2">
                {rawLines.map((line, idx) => (
                  <div
                    key={idx}
                    className="px-3 py-2 bg-gray-900 text-green-400 border border-gray-700 rounded font-mono text-xs whitespace-pre-wrap"
                  >
                    {typeof line === 'string' ? line : JSON.stringify(line, null, 2)}
                  </div>
                ))}
              </div>
      </div>
    </div>
        );
      }
      return null;
    })()}

    {/* Query ID — only show if raw_resp has it */}
    {typeof subdomain.dnsx_raw_resp === 'object' && (subdomain.dnsx_raw_resp as any)?.Id !== undefined && (
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Query ID</div>
      <div className="modal-grid-value text-primary">
        {(subdomain.dnsx_raw_resp as any).Id}
      </div>
    </div>
    )}

    {/* Rcode — only show if different from status_code or raw_resp has it */}
    {typeof subdomain.dnsx_raw_resp === 'object' && (subdomain.dnsx_raw_resp as any)?.Rcode !== undefined && (
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Rcode</div>
      <div className="modal-grid-value text-primary">
        {(subdomain.dnsx_raw_resp as any).Rcode}
      </div>
    </div>
    )}

    {/* Opcode — only show if raw_resp has it */}
    {typeof subdomain.dnsx_raw_resp === 'object' && (subdomain.dnsx_raw_resp as any)?.Opcode !== undefined && (
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Opcode</div>
      <div className="modal-grid-value text-primary">
        {(subdomain.dnsx_raw_resp as any).Opcode}
      </div>
    </div>
    )}

    {/* Recursion Available — only show if raw_resp has it */}
    {typeof subdomain.dnsx_raw_resp === 'object' && (subdomain.dnsx_raw_resp as any)?.RecursionAvailable !== undefined && (
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Recursion Available</div>
      <div className="modal-grid-value text-primary">
        {(subdomain.dnsx_raw_resp as any).RecursionAvailable ? 'Yes' : 'No'}
      </div>
    </div>
    )}

    {/* Authoritative — only show if raw_resp has it */}
    {typeof subdomain.dnsx_raw_resp === 'object' && (subdomain.dnsx_raw_resp as any)?.Authoritative !== undefined && (
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Authoritative</div>
      <div className="modal-grid-value text-primary">
        {(subdomain.dnsx_raw_resp as any).Authoritative ? 'Yes' : 'No'}
      </div>
    </div>
    )}

    {/* Answer Section — only show if raw_resp has Answer array */}
    {typeof subdomain.dnsx_raw_resp === 'object' && Array.isArray((subdomain.dnsx_raw_resp as any)?.Answer) && (subdomain.dnsx_raw_resp as any).Answer.length > 0 && (
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Answer Section</div>
      <div className="modal-grid-value text-primary flex flex-col gap-1">
          {(subdomain.dnsx_raw_resp as any).Answer.map((ans: any, idx: number) => (
            <div key={idx} className="text-sm bg-blue-500/10 p-2 rounded-md border border-blue-500/20">
              <div><span className="font-bold">Name:</span> {ans.Hdr?.Name || 'N/A'}</div>
              <div><span className="font-bold">Type:</span> {ans.Hdr?.Rrtype || 'N/A'}</div>
              <div><span className="font-bold">TTL:</span> {ans.Hdr?.Ttl || 'N/A'}</div>
              <div><span className="font-bold">A:</span> {ans.A || 'N/A'}</div>
            </div>
          ))}
      </div>
    </div>
    )}

    {/* Timestamp — only show if available */}
    {subdomain.dnsx_timestamp && (
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Timestamp</div>
      <div className="modal-grid-value text-primary">
        {subdomain.dnsx_timestamp}
      </div>
    </div>
    )}

  </div>
</div>
<div className="modal-section">
  <br/>
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
  &gt;&gt; TLS Certificate Information
</h3>

<div className="modal-section-content">
  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">

    {/* Host */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Host</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_tls_subject_cn || subdomain.dnsx_host || subdomain.subdomain || 'N/A'}</div>
    </div>

    {/* Page Title */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Page Title</div>
      <div className="modal-grid-value text-primary">{(() => {
        const raw = subdomain.httpx_title || '';
        const cleaned = raw.replace(/^Level\s+\d+\s+Scanned:\s*/i, '').trim();
        return cleaned || 'N/A';
      })()}</div>
    </div>

    {/* Ports */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Open Ports</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-1">
        {ports.length > 0 ? ports.map((p) => {
          const detail = portDetails.find((d: any) => d.port === p);
          return (
            <span key={p} className="px-2 py-0.5 bg-cyan-500/10 border border-cyan-500/30 rounded text-cyan-300 text-xs">
              {p}{detail?.service ? ` (${detail.service})` : ''}
            </span>
          );
        }) : <span className="text-gray-400 text-sm">N/A</span>}
      </div>
    </div>

    {/* Web Server */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Web Server</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_webserver || (subdomain.response_headers?.server) || (subdomain.response_headers?.Server) || 'Unknown'}</div>
    </div>

    {/* Technologies */}
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Technologies</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-2">
        {
          (() => {
            // Gather techs from many possible fields
            const seen = new Set<string>();
            const push = (v?: unknown) => {
              if (!v) return;
              if (Array.isArray(v)) {
                v.forEach(x => { if (typeof x === 'string' && x.trim()) seen.add(x.trim()); });
              } else if (typeof v === 'string' && v.trim()) {
                seen.add(v.trim());
              } else if (typeof v === 'object' && v !== null) {
                Object.keys(v).forEach(k => { if (k && k.trim()) seen.add(k.trim()); });
              }
            };

            push(subdomain.httpx_tech);
            push((subdomain as any).technology);
            push((subdomain as any).technologies);
            if ((subdomain as any).httpx && typeof (subdomain as any).httpx === 'object') {
              push(((subdomain as any).httpx as any).httpx_tech);
            }
            if ((subdomain as any).whatweb && typeof (subdomain as any).whatweb === 'object') {
              push((subdomain as any).whatweb.plugins);
            }

            // Smart filter: hide webserver from tech list ONLY if other techs exist
            const webserver = (subdomain.httpx_webserver || '').trim().toLowerCase();
            const serverHeader = ((subdomain.response_headers?.server) || (subdomain.response_headers?.Server) || '').toString().trim().toLowerCase();
            const allTechs = Array.from(seen).slice(0, 20);
            const filtered = allTechs.filter(t => t.toLowerCase() !== webserver && t.toLowerCase() !== serverHeader);
            // If filtering removes everything, keep all techs (webserver IS a valid technology)
            const arr = filtered.length > 0 ? filtered : allTechs;
            if (arr.length > 0) {
              return arr.map((t, idx) => (
                <span key={idx} className="px-3 py-1 bg-indigo-500/20 text-indigo-200 border border-indigo-500/30 rounded-full text-xs">{t}</span>
              ));
            }

            return <span className="text-gray-400 text-sm">N/A</span>;
          })()
        }
      </div>
    </div>

    {/* Wildcard Certificate */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Wildcard Certificate</div>
      <div className="modal-grid-value text-primary">
        {String(subdomain.httpx_tls_wildcard_certificate) === 'true' ? 'Yes' : 'No'}
      </div>
    </div>

    {/* Subject CN */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Subject CN</div>
      <div className="modal-grid-value text-primary">{lookupField(['httpx_tls_subject_cn','httpx.httpx_tls_subject_cn','httpx.tls.subject_cn','httpx.tls.subject_common_name']) || subdomain.ssl_certificate?.subject_cn || 'N/A'}</div>
    </div>

    {/* Subject Alt Names */}
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Subject Alt Names</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-2">
        {(() => {
          const san = subdomain.httpx_tls_subject_an;
          const sanArr = Array.isArray(san) && san.length > 0 ? san : (Array.isArray(subdomain.ssl_certificate?.dns_names) && subdomain.ssl_certificate.dns_names.length > 0 ? subdomain.ssl_certificate.dns_names : []);
          return sanArr.length > 0 ? sanArr.map((an: string, idx: number) => (
            <span key={idx} className="px-3 py-1 bg-blue-500/20 text-blue-200 border border-blue-500/30 rounded-full text-xs">{an}</span>
          )) : <span className="text-gray-400 text-sm">N/A</span>;
        })()}
      </div>
    </div>

    {/* Issuer CN */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Issuer CN</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_tls_issuer_cn || subdomain.ssl_certificate?.issuer_cn || 'N/A'}</div>
    </div>

    {/* Issuer Org */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Issuer Org</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-2">
        {(() => {
          const org = subdomain.httpx_tls_issuer_org;
          const orgArr = Array.isArray(org) && org.length > 0 ? org : (typeof org === 'string' && org ? [org] : (subdomain.ssl_certificate?.issuer_org ? [subdomain.ssl_certificate.issuer_org] : []));
          return orgArr.length > 0 ? orgArr.map((o: string, idx: number) => (
            <span key={idx} className="px-3 py-1 bg-blue-500/20 text-blue-200 border border-blue-500/30 rounded-full text-xs">{o}</span>
          )) : <span className="text-gray-400 text-sm">N/A</span>;
        })()}
      </div>
    </div>

    {/* Validity Period */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Valid From</div>
      <div className="modal-grid-value text-primary">
        {subdomain.httpx_tls_not_before || subdomain.ssl_certificate?.not_before || 'N/A'}
      </div>
    </div>

    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Valid To</div>
      <div className="modal-grid-value text-primary">
        {subdomain.httpx_tls_not_after || subdomain.ssl_certificate?.not_after || 'N/A'}
      </div>
    </div>

    {/* TLS Version */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">TLS Version</div>
      <div className="modal-grid-value text-primary">
        {lookupField(['httpx_tls_version','httpx.httpx_tls_version','httpx.tls_version','httpx.tls.tls_version','httpx.tls.version']) || subdomain.ssl_certificate?.version || 'N/A'}
      </div>
    </div>

    {/* Cipher */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Cipher</div>
      <div className="modal-grid-value text-primary">
        {lookupField(['httpx_tls_cipher','httpx.httpx_tls_cipher','httpx.tls_cipher','httpx.tls.cipher']) || subdomain.ssl_certificate?.cipher || 'N/A'}
      </div>
    </div>

    {/* Fingerprint Hashes */}
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Fingerprint Hashes</div>
      <div className="modal-grid-value text-primary flex flex-col gap-1">
        {(() => {
          const fh = subdomain.httpx_tls_fingerprint_hash || (subdomain.ssl_certificate as any)?.fingerprint_hash;
          if (fh && (fh.md5 || fh.sha1 || fh.sha256)) {
            return (
              <div className="bg-gray-900 p-3 rounded border border-gray-700">
                <div className="text-xs text-green-400 mb-2">🔐 TLS Certificate Fingerprints:</div>
                {fh.md5 && (
                  <div className="font-mono text-xs">
                    <span className="font-bold text-cyan-400">MD5:</span> 
                    <span className="text-gray-300 ml-2">{fh.md5}</span>
                  </div>
                )}
                {fh.sha1 && (
                  <div className="font-mono text-xs mt-1">
                    <span className="font-bold text-cyan-400">SHA1:</span> 
                    <span className="text-gray-300 ml-2">{fh.sha1}</span>
                  </div>
                )}
                {fh.sha256 && (
                  <div className="font-mono text-xs mt-1">
                    <span className="font-bold text-cyan-400">SHA256:</span> 
                    <span className="text-gray-300 ml-2 break-all">{fh.sha256}</span>
                  </div>
                )}
              </div>
            );
          }
          return <span className="text-gray-400 text-sm">No fingerprint data available</span>;
        })()}
      </div>
    </div>

  </div>
</div>

{/* >> WAF Detection */}
{subdomain.waf && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; WAF Detection
  </h3>
  <div className="modal-section-content">
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Firewall</div>
      <div className="modal-grid-value text-primary">
        <span className="px-3 py-1 bg-orange-500/20 text-orange-300 border border-orange-500/30 rounded-full text-sm font-semibold">
          🛡️ {subdomain.waf}
        </span>
      </div>
    </div>
  </div>
</div>
)}

{/* >> Response Headers */}
{(() => {
  const headers = subdomain.response_headers;
  const hasHeaders = headers && Object.keys(headers).length > 0;
  return (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; Response Headers
  </h3>
  <div className="modal-section-content">
    <div className="modal-grid-item">
      <div className="bg-gray-900 rounded border border-gray-700 p-3 max-h-64 overflow-y-auto">
        {hasHeaders ? (
          Object.entries(headers).map(([key, value], idx) => (
            <div key={idx} className="flex gap-2 text-xs font-mono py-0.5 border-b border-gray-800 last:border-0">
              <span className="text-cyan-400 font-bold shrink-0">{key}:</span>
              <span className="text-gray-300 break-all">{value}</span>
            </div>
          ))
        ) : (
          <div className="text-xs text-gray-500 font-mono">No response headers captured</div>
        )}
      </div>
    </div>
  </div>
</div>
  );
})()}

{/* >> Vulnerabilities — unified from all sources + on-demand nuclei */}
{(() => {
  // Merge vulnerabilities from stored scan data + on-demand nuclei scan
  const storedVulns = Array.isArray(subdomain.vulnerabilities) ? subdomain.vulnerabilities : [];
  const combined = [...storedVulns];
  // Add on-demand nuclei results (dedupe by name+matched_at)
  const existingKeys = new Set(storedVulns.map((v: any) => `${v.name}|${v.matched_at}`));
  for (const v of nucleiVulns) {
    const key = `${v.name}|${v.matched_at}`;
    if (!existingKeys.has(key)) {
      combined.push(v);
      existingKeys.add(key);
    }
  }
  // Filter to real severity vulns for this section
  const realVulns = combined.filter((v: any) => {
    const sev = (v.severity || '').toLowerCase();
    return ['critical', 'high', 'medium', 'low'].includes(sev);
  });

  if (realVulns.length === 0) return null;

  return (
    <div className="modal-section">
      <br />
      <h3 className="modal-section-title text-green-500 text-xl font-bold">
        &gt;&gt; Vulnerabilities ({realVulns.length})
      </h3>
      <div className="modal-section-content">
        <div className="space-y-2">
          {realVulns.map((vuln: any, idx: number) => {
            const sev = (vuln.severity || '').toLowerCase();
            const colors = sev === 'critical' ? 'border-red-600 bg-red-500/10 text-red-300'
              : sev === 'high' ? 'border-orange-500 bg-orange-500/10 text-orange-300'
              : sev === 'medium' ? 'border-yellow-500 bg-yellow-500/10 text-yellow-300'
              : sev === 'low' ? 'border-blue-500 bg-blue-500/10 text-blue-300'
              : 'border-gray-500 bg-gray-500/10 text-gray-300';
            return (
              <div key={idx} className={`rounded-lg border p-3 ${colors}`}>
                <div className="flex items-center justify-between mb-1">
                  <span className="font-semibold text-sm">{vuln.name || 'Unknown'}</span>
                  <div className="flex items-center gap-2">
                    {vuln.cvss_score && <span className="text-xs opacity-70">CVSS: {vuln.cvss_score}</span>}
                    <span className="text-xs px-2 py-0.5 rounded-full border font-bold uppercase">{vuln.severity || 'info'}</span>
                  </div>
                </div>
                {vuln.description && <p className="text-xs opacity-80 mt-1">{vuln.description}</p>}
                {vuln.matched_at && <p className="text-xs font-mono opacity-60 mt-1">@ {vuln.matched_at}</p>}
                <div className="flex items-center gap-3 mt-1">
                  {vuln.tool && <span className="text-xs opacity-50">Tool: {vuln.tool}</span>}
                  {Array.isArray(vuln.cves) && vuln.cves.length > 0 && (
                    <span className="text-xs">
                      {vuln.cves.map((cve: string, ci: number) => (
                        <a key={ci} href={`https://nvd.nist.gov/vuln/detail/${cve}`} target="_blank" rel="noopener noreferrer"
                          className="text-cyan-400 hover:underline mr-2">{cve}</a>
                      ))}
                    </span>
                  )}
                </div>
                {Array.isArray(vuln.references) && vuln.references.length > 0 && (
                  <div className="mt-1 flex flex-wrap gap-1">
                    {vuln.references.slice(0, 3).map((ref: string, ri: number) => (
                      <a key={ri} href={ref} target="_blank" rel="noopener noreferrer"
                        className="text-xs text-blue-400 hover:underline truncate max-w-[200px]">{ref}</a>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
})()}

{/* >> Dirsearch Results */}
{subdomain.dirsearch?.results && subdomain.dirsearch.results.length > 0 && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; Dirsearch Results ({subdomain.dirsearch.results.length})
  </h3>
  <div className="modal-section-content">
    <div className="modal-grid-item">
      <div className="bg-gray-900 rounded border border-gray-700 p-3 max-h-64 overflow-y-auto space-y-1">
        {subdomain.dirsearch.results.map((r: any, idx: number) => (
          <div key={idx} className={`flex items-center gap-2 text-xs font-mono py-1 border-b border-gray-800 last:border-0 ${
            r.status >= 200 && r.status < 300 ? 'text-green-400' : r.status >= 300 && r.status < 400 ? 'text-yellow-400' : 'text-gray-400'
          }`}>
            <span className="font-bold">[{r.status}]</span>
            <span className="break-all">{r.url || r.path || ''}</span>
            {r.length != null && <span className="text-gray-500 ml-auto">{r.length}B</span>}
          </div>
        ))}
      </div>
    </div>
  </div>
</div>
)}

{/* >> Gobuster Results */}
{subdomain.gobuster?.results && subdomain.gobuster.results.length > 0 && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; Gobuster Results ({subdomain.gobuster.results.length})
  </h3>
  <div className="modal-section-content">
    <div className="modal-grid-item">
      <div className="bg-gray-900 rounded border border-gray-700 p-3 max-h-64 overflow-y-auto space-y-1">
        {subdomain.gobuster.results.map((r: any, idx: number) => (
          <div key={idx} className={`flex items-center gap-2 text-xs font-mono py-1 border-b border-gray-800 last:border-0 ${
            r.status >= 200 && r.status < 300 ? 'text-green-400' : r.status >= 300 && r.status < 400 ? 'text-yellow-400' : 'text-gray-400'
          }`}>
            <span className="font-bold">[{r.status}]</span>
            <span className="break-all">{r.path || ''}</span>
          </div>
        ))}
      </div>
    </div>
  </div>
</div>
)}

{/* >> DIG DNS Records */}
{subdomain.dig && subdomain.dig.total_records && subdomain.dig.total_records > 0 && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; DNS Records — dig ({subdomain.dig.total_records} records)
  </h3>
  <div className="modal-section-content">
    {subdomain.dig.record_types_found && (
      <div className="flex flex-wrap gap-2 mb-3">
        {subdomain.dig.record_types_found.map((rt: string, idx: number) => (
          <span key={idx} className="px-2 py-0.5 bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 rounded-full text-xs font-mono">{rt}</span>
        ))}
      </div>
    )}
    {subdomain.dig.records && Object.entries(subdomain.dig.records).map(([rtype, entries]: [string, any[]]) => (
      <div key={rtype} className="mb-3">
        <div className="text-sm font-bold text-purple-400 mb-1">{rtype} Records</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 max-h-40 overflow-y-auto space-y-1">
          {entries.map((entry: any, idx: number) => (
            <div key={idx} className="flex items-center gap-3 text-xs font-mono py-1 border-b border-gray-800 last:border-0 text-gray-300">
              <span className="text-cyan-400 min-w-[60px]">{rtype}</span>
              <span className="text-gray-500">TTL:{entry.ttl}</span>
              <span className="text-green-300 break-all">{entry.value}</span>
            </div>
          ))}
        </div>
      </div>
    ))}
    {subdomain.dig.vulnerabilities && subdomain.dig.vulnerabilities.length > 0 && (
      <div className="mt-2 space-y-1">
        {subdomain.dig.vulnerabilities.map((v: any, idx: number) => (
          <div key={idx} className={`text-xs px-2 py-1 rounded ${v.severity === 'medium' ? 'bg-yellow-500/10 text-yellow-300 border border-yellow-500/30' : 'bg-blue-500/10 text-blue-300 border border-blue-500/30'}`}>
            ⚠ {v.name}: {v.description}
          </div>
        ))}
      </div>
    )}
  </div>
</div>
)}

{/* >> SQLMap Results */}
{subdomain.sqlmap && (subdomain.sqlmap.scan_completed || subdomain.sqlmap.injectable_params?.length || subdomain.sqlmap.skipped) && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-red-400 text-xl font-bold">
    &gt;&gt; SQLMap — SQL Injection Scan
  </h3>
  <div className="modal-section-content">
    {subdomain.sqlmap.skipped ? (
      <div className="flex items-center gap-3 mb-3">
        <span className="px-3 py-1 rounded-full text-xs font-bold bg-gray-600/20 text-gray-400 border border-gray-500/30">
          ⏭️ SKIPPED
        </span>
        <span className="text-xs text-gray-500">{subdomain.sqlmap.reason}</span>
      </div>
    ) : (
    <>
    <div className="flex items-center gap-3 mb-3">
      <span className={`px-3 py-1 rounded-full text-xs font-bold ${subdomain.sqlmap.injectable_params && subdomain.sqlmap.injectable_params.length > 0 ? 'bg-red-600/30 text-red-300 border border-red-500' : 'bg-green-600/20 text-green-300 border border-green-500/30'}`}>
        {subdomain.sqlmap.injectable_params && subdomain.sqlmap.injectable_params.length > 0 ? `🔴 ${subdomain.sqlmap.injectable_params.length} INJECTABLE` : '🟢 NO INJECTIONS'}
      </span>
      {subdomain.sqlmap.target && <span className="text-xs text-gray-400 font-mono">{subdomain.sqlmap.target}</span>}
    </div>
    {subdomain.sqlmap.injectable_params && subdomain.sqlmap.injectable_params.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-red-400 mb-1">Injectable Parameters</div>
        <div className="bg-gray-900 rounded border border-red-700/50 p-2 space-y-1 max-h-40 overflow-y-auto">
          {subdomain.sqlmap.injectable_params.map((p: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-red-300 py-0.5">{p}</div>
          ))}
        </div>
      </div>
    )}
    {subdomain.sqlmap.payloads && subdomain.sqlmap.payloads.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-orange-400 mb-1">Payloads Found ({subdomain.sqlmap.payloads.length})</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 space-y-1 max-h-40 overflow-y-auto">
          {subdomain.sqlmap.payloads.map((p: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-orange-300 py-0.5">{p}</div>
          ))}
        </div>
      </div>
    )}
    {subdomain.sqlmap.error && <div className="text-xs text-yellow-400">⚠ {subdomain.sqlmap.error}</div>}
    </>
    )}
  </div>
</div>
)}

{/* >> WPScan WordPress Results */}
{subdomain.wpscan && (subdomain.wpscan.scan_completed || subdomain.wpscan.skipped) && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-blue-400 text-xl font-bold">
    &gt;&gt; WPScan — WordPress Security
  </h3>
  <div className="modal-section-content">
    {subdomain.wpscan.skipped ? (
      <div className="flex items-center gap-3 mb-3">
        <span className="px-3 py-1 rounded-full text-xs font-bold bg-gray-600/20 text-gray-400 border border-gray-500/30">
          ⏭️ SKIPPED
        </span>
        <span className="text-xs text-gray-500">{subdomain.wpscan.reason}</span>
      </div>
    ) : (
    <>
    <div className="flex items-center gap-3 mb-3">
      <span className={`px-3 py-1 rounded-full text-xs font-bold ${subdomain.wpscan.is_wordpress ? 'bg-blue-600/20 text-blue-300 border border-blue-500/30' : 'bg-gray-600/20 text-gray-300 border border-gray-500/30'}`}>
        {subdomain.wpscan.is_wordpress ? '🔵 WordPress Detected' : '⚪ Not WordPress'}
      </span>
      {subdomain.wpscan.wp_version && <span className="text-xs text-gray-400 font-mono">v{subdomain.wpscan.wp_version}</span>}
    </div>
    {subdomain.wpscan.plugins && Object.keys(subdomain.wpscan.plugins).length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-blue-400 mb-1">Plugins ({Object.keys(subdomain.wpscan.plugins).length})</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 space-y-1 max-h-40 overflow-y-auto">
          {Object.entries(subdomain.wpscan.plugins).map(([name, info]: [string, any]) => (
            <div key={name} className="flex items-center gap-2 text-xs font-mono py-0.5 border-b border-gray-800 last:border-0">
              <span className="text-blue-300">{name}</span>
              <span className="text-gray-500">v{info.version || '?'}</span>
              {info.outdated && <span className="text-yellow-400 text-[10px]">OUTDATED</span>}
              {info.vuln_count > 0 && <span className="text-red-400 text-[10px] font-bold">{info.vuln_count} VULN{info.vuln_count > 1 ? 'S' : ''}</span>}
            </div>
          ))}
        </div>
      </div>
    )}
    {subdomain.wpscan.themes && Object.keys(subdomain.wpscan.themes).length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-purple-400 mb-1">Themes</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 space-y-1">
          {Object.entries(subdomain.wpscan.themes).map(([name, info]: [string, any]) => (
            <div key={name} className="flex items-center gap-2 text-xs font-mono">
              <span className="text-purple-300">{name}</span>
              <span className="text-gray-500">v{info.version || '?'}</span>
              {info.vuln_count > 0 && <span className="text-red-400 text-[10px] font-bold">{info.vuln_count} VULN{info.vuln_count > 1 ? 'S' : ''}</span>}
            </div>
          ))}
        </div>
      </div>
    )}
    {subdomain.wpscan.users && subdomain.wpscan.users.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-yellow-400 mb-1">Enumerated Users</div>
        <div className="flex flex-wrap gap-1">
          {subdomain.wpscan.users.map((u: string, idx: number) => (
            <span key={idx} className="px-2 py-0.5 bg-yellow-500/15 text-yellow-300 border border-yellow-500/30 rounded text-xs font-mono">{u}</span>
          ))}
        </div>
      </div>
    )}
    {subdomain.wpscan.interesting_findings && subdomain.wpscan.interesting_findings.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-cyan-400 mb-1">Interesting Findings</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 space-y-1 max-h-32 overflow-y-auto">
          {subdomain.wpscan.interesting_findings.map((f: string, idx: number) => (
            <div key={idx} className="text-xs text-cyan-300 font-mono">{f}</div>
          ))}
        </div>
      </div>
    )}
    {subdomain.wpscan.error && <div className="text-xs text-yellow-400">⚠ {subdomain.wpscan.error}</div>}
    </>
    )}
  </div>
</div>
)}

{/* >> GAU (GetAllURLs) Results */}
{subdomain.gau && subdomain.gau.total_urls && subdomain.gau.total_urls > 0 && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; GAU — Archived URLs ({subdomain.gau.total_urls} found)
  </h3>
  <div className="modal-section-content">
    <div className="flex flex-wrap gap-3 mb-3">
      {subdomain.gau.js_files && subdomain.gau.js_files.length > 0 && (
        <span className="px-2 py-0.5 bg-yellow-500/15 text-yellow-300 border border-yellow-500/30 rounded-full text-xs">JS Files: {subdomain.gau.js_files.length}</span>
      )}
      {subdomain.gau.api_endpoints && subdomain.gau.api_endpoints.length > 0 && (
        <span className="px-2 py-0.5 bg-purple-500/15 text-purple-300 border border-purple-500/30 rounded-full text-xs">API Endpoints: {subdomain.gau.api_endpoints.length}</span>
      )}
      {subdomain.gau.param_urls && subdomain.gau.param_urls.length > 0 && (
        <span className="px-2 py-0.5 bg-orange-500/15 text-orange-300 border border-orange-500/30 rounded-full text-xs">Parameterized: {subdomain.gau.param_urls.length}</span>
      )}
      {subdomain.gau.interesting_urls && subdomain.gau.interesting_urls.length > 0 && (
        <span className="px-2 py-0.5 bg-red-500/15 text-red-300 border border-red-500/30 rounded-full text-xs">Sensitive: {subdomain.gau.interesting_urls.length}</span>
      )}
    </div>
    {subdomain.gau.interesting_urls && subdomain.gau.interesting_urls.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-red-400 mb-1">🔥 Sensitive URLs</div>
        <div className="bg-gray-900 rounded border border-red-700/30 p-2 max-h-40 overflow-y-auto space-y-1">
          {subdomain.gau.interesting_urls.slice(0, 50).map((u: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-red-300 break-all py-0.5">{u}</div>
          ))}
        </div>
      </div>
    )}
    {subdomain.gau.api_endpoints && subdomain.gau.api_endpoints.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-purple-400 mb-1">API Endpoints</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 max-h-32 overflow-y-auto space-y-1">
          {subdomain.gau.api_endpoints.slice(0, 30).map((u: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-purple-300 break-all py-0.5">{u}</div>
          ))}
        </div>
      </div>
    )}
    {subdomain.gau.js_files && subdomain.gau.js_files.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-yellow-400 mb-1">JavaScript Files</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 max-h-32 overflow-y-auto space-y-1">
          {subdomain.gau.js_files.slice(0, 30).map((u: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-yellow-300 break-all py-0.5">{u}</div>
          ))}
        </div>
      </div>
    )}
    {/* All URLs fallback — show when no categorized URLs exist */}
    {subdomain.gau.urls && subdomain.gau.urls.length > 0 && (
      !(subdomain.gau.interesting_urls?.length > 0 || subdomain.gau.api_endpoints?.length > 0 || subdomain.gau.js_files?.length > 0)
    ) && (
      <div className="mb-3">
        <div className="text-sm font-bold text-gray-400 mb-1">All URLs ({subdomain.gau.urls.length})</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 max-h-40 overflow-y-auto space-y-1">
          {subdomain.gau.urls.slice(0, 50).map((u: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-gray-300 break-all py-0.5">{u}</div>
          ))}
        </div>
      </div>
    )}
    {subdomain.gau.error && <div className="text-xs text-yellow-400">⚠ {subdomain.gau.error}</div>}
  </div>
</div>
)}

{/* >> Waybackurls Results */}
{subdomain.waybackurls && subdomain.waybackurls.total_urls && subdomain.waybackurls.total_urls > 0 && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; Waybackurls — Machine Archives ({subdomain.waybackurls.total_urls} URLs)
  </h3>
  <div className="modal-section-content">
    {subdomain.waybackurls.extensions && Object.keys(subdomain.waybackurls.extensions).length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-cyan-400 mb-1">File Extensions Distribution</div>
        <div className="flex flex-wrap gap-1">
          {Object.entries(subdomain.waybackurls.extensions).slice(0, 20).map(([ext, count]: [string, any]) => (
            <span key={ext} className="px-2 py-0.5 bg-cyan-500/10 text-cyan-300 border border-cyan-500/20 rounded text-xs font-mono">
              .{ext} <span className="text-gray-500">({count})</span>
            </span>
          ))}
        </div>
      </div>
    )}
    {subdomain.waybackurls.interesting_urls && subdomain.waybackurls.interesting_urls.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-red-400 mb-1">🔥 Sensitive URLs ({subdomain.waybackurls.interesting_urls.length})</div>
        <div className="bg-gray-900 rounded border border-red-700/30 p-2 max-h-40 overflow-y-auto space-y-1">
          {subdomain.waybackurls.interesting_urls.slice(0, 50).map((u: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-red-300 break-all py-0.5">{u}</div>
          ))}
        </div>
      </div>
    )}
    {subdomain.waybackurls.param_urls && subdomain.waybackurls.param_urls.length > 0 && (
      <div className="mb-3">
        <div className="text-sm font-bold text-orange-400 mb-1">Parameterized URLs ({subdomain.waybackurls.param_urls.length})</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 max-h-32 overflow-y-auto space-y-1">
          {subdomain.waybackurls.param_urls.slice(0, 30).map((u: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-orange-300 break-all py-0.5">{u}</div>
          ))}
        </div>
      </div>
    )}
    {/* All URLs fallback — show when no categorized URLs exist */}
    {subdomain.waybackurls.urls && subdomain.waybackurls.urls.length > 0 && (
      !(subdomain.waybackurls.interesting_urls?.length > 0 || subdomain.waybackurls.param_urls?.length > 0)
    ) && (
      <div className="mb-3">
        <div className="text-sm font-bold text-gray-400 mb-1">All URLs ({subdomain.waybackurls.urls.length})</div>
        <div className="bg-gray-900 rounded border border-gray-700 p-2 max-h-40 overflow-y-auto space-y-1">
          {subdomain.waybackurls.urls.slice(0, 50).map((u: string, idx: number) => (
            <div key={idx} className="text-xs font-mono text-gray-300 break-all py-0.5">{u}</div>
          ))}
        </div>
      </div>
    )}
    {subdomain.waybackurls.error && <div className="text-xs text-yellow-400">⚠ {subdomain.waybackurls.error}</div>}
  </div>
</div>
)}

{/* >> Amass Subdomain Enumeration — REMOVED: redundant with subfinder */}
{/* amass commented out — subdomain discovery is fully handled by subfinder
{subdomain.amass && (subdomain.amass.skipped || (subdomain.amass.subdomains && subdomain.amass.subdomains.length > 0)) && (
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; Amass — Passive Enumeration {!subdomain.amass.skipped && `(${subdomain.amass.total || subdomain.amass.subdomains?.length || 0})`}
  </h3>
  <div className="modal-section-content">
    {subdomain.amass.skipped ? (
      <div className="flex items-center gap-3 mb-3">
        <span className="px-3 py-1 rounded-full text-xs font-bold bg-gray-600/20 text-gray-400 border border-gray-500/30">
          ⏭️ SKIPPED
        </span>
        <span className="text-xs text-gray-500">{subdomain.amass.reason}</span>
      </div>
    ) : (
    <div className="bg-gray-900 rounded border border-gray-700 p-3 max-h-48 overflow-y-auto space-y-1">
      {subdomain.amass.subdomains?.map((s: string, idx: number) => (
        <div key={idx} className="text-xs font-mono text-green-300 py-0.5 border-b border-gray-800 last:border-0">{s}</div>
      ))}
    </div>
    )}
  </div>
</div>
)}
*/}

{/* <div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; Directory Bruteforce Results (FFUF)
  </h3>

  <div className="modal-section-content">
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">
        FFUF Matches
      </div>
      <div className="modal-grid-value text-primary">
        {(() => {
          // Check multiple sources for FFUF data
          const ffufData = ffufResults || 
                          subdomain.ffuf?.results || 
                          subdomain.ffuf_results || 
                          [];
          
          if (Array.isArray(ffufData) && ffufData.length > 0) {
            return (
              <div className="flex flex-wrap gap-2">
                {ffufData.map((line, idx) => (
                  <span
                    key={idx}
                    className={`px-3 py-1 rounded-full text-xs border ${
                      line.includes("200")
                        ? "bg-green-500/20 text-green-200 border-green-500/30"
                        : line.includes("301")
                        ? "bg-yellow-500/20 text-yellow-200 border-yellow-500/30"
                        : "bg-gray-500/20 text-gray-200 border-gray-500/30"
                    }`}
                  >
                    {line}
                  </span>
                ))}
              </div>
            );
          }
          return (
            <span className="text-gray-400 text-sm">
              No directories scanned yet - run Directory Bruteforce to discover hidden paths
            </span>
          );
        })()}
      </div>
    </div>
  </div>
</div> */}
<FFUFResultSection
  ffufResults={ffufResults}
  baseUrl={`${(subdomain.httpx_tls_probe_status || subdomain.httpx_tls_version || subdomain.httpx_tls_subject_cn || subdomain.ssl_certificate?.subject_cn) ? 'https' : 'http'}://${subdomain.subdomain}`}
/>

{/* 🧠 AI RISK ANALYSIS SECTION */}
<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; AI Security Risk Analysis (HexStrike)
  </h3>

  <div className="modal-section-content">
    {subdomain.risk_analysis ? (
      <div className="space-y-4">
        {/* Risk Score Display */}
        <div className={`rounded-lg border-2 p-4 ${
          (subdomain.risk_analysis.risk_score || 0) >= 80
            ? 'bg-red-500/10 text-red-300 border-red-500/30'
            : (subdomain.risk_analysis.risk_score || 0) >= 60
            ? 'bg-orange-500/10 text-orange-300 border-orange-500/30'
            : (subdomain.risk_analysis.risk_score || 0) >= 40
            ? 'bg-yellow-500/10 text-yellow-300 border-yellow-500/30'
            : (subdomain.risk_analysis.risk_score || 0) >= 20
            ? 'bg-blue-500/10 text-blue-300 border-blue-500/30'
            : 'bg-green-500/10 text-green-300 border-green-500/30'
        }`}>
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-semibold">Risk Score</span>
            <span className="text-3xl font-bold">{subdomain.risk_analysis.risk_score || 0}/100</span>
          </div>
          <div className="w-full bg-slate-700 rounded-full h-3 overflow-hidden">
            <div
              className={`h-full transition-all duration-300 ${
                (subdomain.risk_analysis.risk_score || 0) >= 80
                  ? 'bg-red-500'
                  : (subdomain.risk_analysis.risk_score || 0) >= 60
                  ? 'bg-orange-500'
                  : (subdomain.risk_analysis.risk_score || 0) >= 40
                  ? 'bg-yellow-500'
                  : (subdomain.risk_analysis.risk_score || 0) >= 20
                  ? 'bg-blue-500'
                  : 'bg-green-500'
              }`}
              style={{ width: `${subdomain.risk_analysis.risk_score || 0}%` }}
            />
          </div>
          <div className="mt-2 flex items-center justify-between">
            <span className="text-xs opacity-70">Risk Level</span>
            <span className="text-sm font-bold">
              {(subdomain.risk_analysis.risk_score || 0) >= 80
                ? 'CRITICAL'
                : (subdomain.risk_analysis.risk_score || 0) >= 60
                ? 'HIGH'
                : (subdomain.risk_analysis.risk_score || 0) >= 40
                ? 'MEDIUM'
                : (subdomain.risk_analysis.risk_score || 0) >= 20
                ? 'LOW'
                : 'MINIMAL'}
            </span>
          </div>
        </div>

        {/* AI Summary */}
        {subdomain.risk_analysis.summary && (
          <div className="modal-grid-item">
            <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">AI Summary</div>
            <div className="modal-grid-value text-primary">
              <p className="text-sm leading-relaxed">{subdomain.risk_analysis.summary}</p>
            </div>
          </div>
        )}

        {/* Identified Risks */}
        {subdomain.risk_analysis.identified_risks && subdomain.risk_analysis.identified_risks.length > 0 && (
          <div className="modal-grid-item">
            <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">⚠️ Identified Risks</div>
            <div className="modal-grid-value">
              <ul className="space-y-2">
                {subdomain.risk_analysis.identified_risks.map((risk, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-sm text-red-300">
                    <span className="text-red-500 shrink-0">•</span>
                    <span>{risk}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {/* Recommended Fixes */}
        {subdomain.risk_analysis.recommended_fixes && subdomain.risk_analysis.recommended_fixes.length > 0 && (
          <div className="modal-grid-item">
            <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">✅ Recommended Fixes</div>
            <div className="modal-grid-value">
              <ul className="space-y-2">
                {subdomain.risk_analysis.recommended_fixes.map((fix, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-sm text-green-300">
                    <span className="text-green-500 shrink-0">✓</span>
                    <span>{fix}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {/* Analysis Timestamp */}
        {subdomain.risk_analyzed_at && (
          <div className="modal-grid-item">
            <div className="modal-grid-label text-[#BF40BF] text-sm font-mono opacity-70">Analyzed At</div>
            <div className="modal-grid-value text-primary text-xs opacity-70">
              {new Date(subdomain.risk_analyzed_at).toLocaleString()}
            </div>
          </div>
        )}
      </div>
    ) : (
      <div className="flex flex-col gap-2 p-4 bg-slate-500/10 border border-slate-500/30 rounded-lg">
        <span className="text-slate-300 text-sm font-semibold">🛡️ Risk Assessment</span>
        <span className="text-gray-400 text-xs">
          No critical risks identified by the automated scan. The subdomain was analyzed using HexStrike AI tools (nuclei, nmap, tlsx, ffuf, etc.).
        </span>
      </div>
    )}
  </div>
</div>

<div className="modal-section">
  <br />
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; Identified CVEs
  </h3>

  <div className="modal-section-content">
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
      <div className="modal-grid-item md:col-span-2">
        <div className="flex items-center justify-between mb-2">
          <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">CVEs</div>
          <button
            onClick={handleNucleiScan}
            disabled={nucleiLoading}
            className="px-4 py-1.5 bg-purple-600 hover:bg-purple-700 disabled:bg-purple-800 disabled:cursor-not-allowed text-white rounded-lg text-xs font-medium transition-colors flex items-center gap-2"
          >
            {nucleiLoading ? (
              <>
                <svg className="animate-spin h-3 w-3" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
                Scanning...
              </>
            ) : 'Scan CVEs (Nuclei)'}
          </button>
        </div>
        <div className="modal-grid-value flex flex-wrap gap-2 relative">
          {(() => {
            // Build unified CVE list from all available sources
            const cveMap = new Map<string, { cve: string; severity: string; desc: string; cvss_score?: number }>();

            // 1. Primary: Extract from vulnerabilities array (has severity + description)
            const allVulns = [
              ...(Array.isArray(subdomain.vulnerabilities) ? subdomain.vulnerabilities : []),
              ...nucleiVulns,
            ];
            for (const vuln of allVulns) {
              if (Array.isArray(vuln.cves)) {
                for (const cveId of vuln.cves) {
                  if (cveId && !cveMap.has(cveId)) {
                    cveMap.set(cveId, {
                      cve: cveId,
                      severity: vuln.severity || '',
                      desc: vuln.description || vuln.name || '',
                      cvss_score: vuln.cvss_score,
                    });
                  }
                }
              }
            }

            // 2. Supplementary: cves[] array (just IDs, add if not already present)
            const cveIds = [...(Array.isArray(subdomain.cves) ? subdomain.cves : []), ...nucleiCves];
            for (const cveId of cveIds) {
              if (cveId && !cveMap.has(cveId)) {
                cveMap.set(cveId, { cve: cveId, severity: '', desc: '' });
              }
            }

            // 3. cohere_cves (if present)
            if (Array.isArray(subdomain.cohere_cves)) {
              for (const c of subdomain.cohere_cves) {
                const id = c.cve || c.cve_id || '';
                if (id && !cveMap.has(id)) {
                  cveMap.set(id, { cve: id, severity: c.severity || '', desc: c.desc || c.description || '' });
                }
              }
            }

            // 4. cve_details (if present)
            if (Array.isArray(subdomain.cve_details)) {
              for (const c of subdomain.cve_details) {
                const id = c.cve_id || c.cve || '';
                if (id && !cveMap.has(id)) {
                  cveMap.set(id, { cve: id, severity: c.severity || '', desc: c.description || '' });
                }
              }
            }

            const cveList = Array.from(cveMap.values());

            if (cveList.length === 0) {
              return (
                <div className="flex flex-col gap-2">
                  <span className="text-green-400 text-sm font-semibold">No CVEs identified</span>
                  <span className="text-gray-400 text-xs">
                    Click "Scan CVEs (Nuclei)" to run an on-demand vulnerability scan, or no CVEs were found in the main scan.
                  </span>
                </div>
              );
            }

            return cveList.map((cve, idx) => {
              const severity = (cve.severity || '').toLowerCase();
              const colorMap: Record<string, { border: string; text: string; bg: string }> = {
                critical: { border: 'border-red-600', text: 'text-red-200', bg: 'bg-red-600/15' },
                high: { border: 'border-red-500', text: 'text-red-300', bg: 'bg-red-500/10' },
                medium: { border: 'border-yellow-500', text: 'text-yellow-300', bg: 'bg-yellow-500/10' },
                low: { border: 'border-green-500', text: 'text-green-300', bg: 'bg-green-500/10' },
              };
              const c = colorMap[severity] || { border: 'border-gray-500', text: 'text-gray-300', bg: 'bg-gray-500/10' };

              return (
                <div key={idx} className="relative group">
                  <a
                    href={`https://nvd.nist.gov/vuln/detail/${cve.cve}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className={`px-3 py-1 ${c.bg} ${c.text} ${c.border} border rounded-full text-xs cursor-pointer hover:underline`}
                  >
                    {cve.cve} {severity && <span className="opacity-60 ml-1">({severity})</span>}
                  </a>
                  {cve.desc && (
                    <div className="absolute z-50 bottom-full left-1/2 -translate-x-1/2 mb-2 hidden group-hover:block w-72 bg-zinc-800 text-zinc-100 text-xs p-3 rounded-md shadow-lg transition-all">
                      <div className="font-semibold mb-1">{cve.cve}</div>
                      {severity && <div className="text-xs opacity-70 mb-1 uppercase">{severity}{cve.cvss_score ? ` (CVSS: ${cve.cvss_score})` : ''}</div>}
                      <div>{cve.desc}</div>
                    </div>
                  )}
                </div>
              );
            });
          })()}
        </div>
      </div>
    </div>
  </div>
</div>
</div>
        </div>
      </div>
    </div>
  );
}