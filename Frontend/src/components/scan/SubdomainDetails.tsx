import { useEffect,useState } from 'react';
import mapboxgl from "mapbox-gl";
import "mapbox-gl/dist/mapbox-gl.css";
import { useRef } from 'react';
import { RefreshCw } from "lucide-react";
import PDFDownloadButton from './PDFDownloadButton'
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
import type { Subdomain } from '../../types/subdomain';

interface SubdomainDetailsProps {
  subdomain: Subdomain;
  onClose: () => void;
}
  const latitude = 51.5074;
  const longitude = -0.1278;

  
export default function SubdomainDetails({ subdomain, onClose }: SubdomainDetailsProps) {
  // ✅ Put your own Mapbox Access Token here
   const [isOpen, setIsOpen] = useState(false);
  const mapContainer = useRef<HTMLDivElement | null>(null);
  const mapInstance = useRef<mapboxgl.Map | null>(null);

  mapboxgl.accessToken = 'pk.eyJ1IjoicmFodWwxMjM0amkiLCJhIjoiY20xdXFyOWloMDNxbTJqczdwMGYxbDRqeiJ9.vyf3dcUVhcM8a5R_K5VC-A';
  
  useEffect(() => {
    document.body.classList.add('modal-open');
    return () => document.body.classList.remove('modal-open');
  }, []);

  const getStatusIcon = (status: number) => {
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
  const handleClick = async () => {
    setLoading(true);
    try {
      const response = await fetch("http://localhost:5000/api/scan_subdomain", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
         body: JSON.stringify({ subdomain: subdomain.domain }),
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


  const [ports, setPorts] = useState(subdomain.nmap?.open_ports || []);

  // ✅ On mount: if no open_ports, fetch once from DB
  useEffect(() => {
    if (!subdomain.nmap?.open_ports?.length) {
      fetchPorts();
    } else {
      // If you open another card with data, reset local state to prop
      setPorts(subdomain.nmap.open_ports);
    }
  }, [subdomain]);

  const fetchPorts = async () => {
    try {
      const res = await fetch(`http://127.0.0.1:5000/api/getPorts?subdomain=${subdomain.domain}`);
      const data = await res.json();
      setPorts(data.open_ports || []);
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
    const firstIP = subdomain.ip?.[0];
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
      mapInstance.current = new mapboxgl.Map({
        container: mapContainer.current,
        style: "mapbox://styles/mapbox/streets-v11",
        center: [location.lng, location.lat],
        zoom: 8,
      });

      // ✅ Add marker
      new mapboxgl.Marker().setLngLat([location.lng, location.lat]).addTo(mapInstance.current);
    }
  }, [location]);

  return (
    <div className="modal-overlay " onClick={onClose}>
      <div className="modal-panel " onClick={e => e.stopPropagation()}>
        
<div className="modal-header flex items-center justify-between gap-4">
  {/* Domain name and Visit button group */}
  <div className="flex items-center gap-4 flex-grow overflow-hidden">
    <h2 className="modal-title font-mono text-2xl tracking-wider truncate">
      <span className="text-primary-70">&gt;</span> {subdomain.domain}
    </h2>
    <a
      href={`http://${subdomain.domain}`}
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

    <button
      onClick={refreshPorts}
      disabled={refreshing}
      className={`text-base px-4 py-1.5 rounded-full border text-indigo-400 transition flex items-center gap-2 shrink-0
        ${refreshing
          ? "bg-indigo-500/30 border-indigo-500/50 cursor-not-allowed"
          : "bg-indigo-500/10 border-indigo-500/30 hover:bg-indigo-500/20"
        }`}
    >
      <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`} />
      {refreshing ? "Refreshing..." : "Refresh Ports"}
    </button>

    <PDFDownloadButton subdomain={subdomain} />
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
                    {subdomain.domain}
                  </div>
                </div>
                <div className="modal-grid-item">
                  {/* <div className="modal-grid-label">IP Addresses</div> */}
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">IP Address</div>

                  <div className="modal-grid-value text-primary flex flex-wrap gap-2">
                    {subdomain.ip && subdomain.ip.length > 0 ? (
                      subdomain.ip.map((ip, index) => (
                        <span
                          key={index}
                          className="px-2 py-1 text-xs rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30"
                        >
                          {ip}
                        </span>
                      ))
                    ) : (
                      <span className="text-primary-50">No IP addresses found</span>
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
          {/* ✅ Container with reduced height */}
          <div
            ref={mapContainer}
            className="rounded border border-[#00FFFF] overflow-hidden"
            style={{ height: "200px", width: "100%" }}
          />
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
                    {subdomain.http?.[0] && getStatusIcon(subdomain.http[0])}
                    {getStatusBadge(subdomain.http?.[0])}
                    <span className="text-primary-50">{subdomain.http?.[1] || ''}</span>
                  </div>
                </div>
                <div className="modal-grid-item">
                  {/* <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">HTTPS Status</div> */}
                  {/* <div className="modal-grid-label text-xl font-mono bg-black text-green-500 p-2 rounded">HTTPS Status</div> */}
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono ">
  HTTPS Status
</div>

                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    {subdomain.https?.[0] && getStatusIcon(subdomain.https[0])}
                    {getStatusBadge(subdomain.https?.[0])}
                    <span className="text-primary-50">{subdomain.https?.[2] || ''}</span>
                  </div>
                </div>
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
                ports.map((port) => (
                  <span
                    key={port}
                    className="px-2 py-1 bg-[#00FFFF]/10 border border-[#00FFFF] rounded text-[#00FFFF] text-sm"
                  >
                    {port}
                  </span>
                ))
              ) : (
                <span className="text-primary-50">
                  No Open Ports found
                </span>
              )}
            </div>

            
          </div>
        </div>
      </div>
    </div>

       
          <div className="modal-section">
            <h3 className="modal-section-title text-green-500 text-xl font-bold">&gt;&gt; SSL Certificate</h3>
            <div className="modal-section-content">
              <div className="grid grid-cols-2 gap-4">
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Status</div>
                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    {getSSLStatus()}
                  </div>
                </div>
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Expiry Date</div>
                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    <Clock className="text-primary-50" size={16} />
                    <span>{subdomain.httpx_tls_not_after || subdomain.httpx?.httpx_tls_not_after || subdomain.cert?.[1] || subdomain.cert_details?.valid_to || 'N/A'}</span>
                  </div>
                </div>
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Subject</div>
                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    <Globe className="text-primary-50" size={16} />
                    <span>{subdomain.httpx_tls_subject_cn || subdomain.httpx?.httpx_tls_subject_cn || subdomain.cert_details?.subject_common_name || subdomain.cert?.[2] || 'N/A'}</span>
                  </div>
                </div>
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Issuer</div>
                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    <Shield className="text-primary-50" size={16} />
                    <span>{subdomain.httpx_tls_issuer_cn || subdomain.httpx?.httpx_tls_issuer_cn || subdomain.cert_details?.issuer_common_name || 'N/A'}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="modal-section">
            <h3 className="modal-section-title text-green-500 text-xl font-bold">&gt;&gt; Certificate Details</h3>
            <div className="modal-section-content">
              <div className="grid grid-cols-2 gap-4">
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Serial Number</div>
                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    <Circle className="text-primary-50" size={16} />
                    <span className="font-mono">{subdomain.cert_details?.serial_number || (subdomain.cert_details?.full_raw as any)?.serialNumber || 'N/A'}</span>
                  </div>
                </div>
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Valid From</div>
                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    <Clock className="text-primary-50" size={16} />
                    <span>{subdomain.httpx_tls_not_before || subdomain.httpx?.httpx_tls_not_before || subdomain.cert_details?.valid_from || 'N/A'}</span>
                  </div>
                </div>
                <div className="modal-grid-item">
                  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono" >Valid To</div>
                  <div className="modal-grid-value text-primary flex items-center gap-2">
                    <Clock className="text-primary-50" size={16} />
                    <span>{subdomain.httpx_tls_not_after || subdomain.httpx?.httpx_tls_not_after || subdomain.cert_details?.valid_to || 'N/A'}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
         
<div className="modal-section">
  <h3 className="modal-section-title text-green-500 text-xl font-bold">
    &gt;&gt; Cert Info and Tech Stack
  </h3>
  
  {/* <div className="modal-section-content">
    <div className="bg-black p-4 rounded-md text-gray-200 font-mono text-sm space-y-2 border border-gray-700 shadow-lg">
      {(() => {
        // Build cleaned entries only if they have values
        const entries = Object.entries(subdomain.whatweb?.plugins || {}).map(([pluginName, pluginData]) => {
          const extractValues = (obj) => {
            let results = [];
            for (const key in obj) {
              const val = obj[key];
              if (key === "string" && Array.isArray(val)) {
                results = results.concat(val);
              } else if (
                typeof val === "string" ||
                typeof val === "number" ||
                typeof val === "boolean"
              ) {
                results.push(val);
              } else if (typeof val === "object" && val !== null) {
                const keys = Object.keys(val);
                const isIndexed = keys.every(k => /^\d+$/.test(k));
                if (isIndexed) {
                  results = results.concat(Object.values(val));
                } else {
                  results = results.concat(extractValues(val));
                }
              }
            }
            return results;
          };

          const values = extractValues(pluginData).filter(v => v !== '' && v !== null && v !== undefined);
          return values.length ? { pluginName, valueText: values.join(', ') } : null;
        }).filter(Boolean);

        return entries.length ? (
          entries.map(({ pluginName, valueText }, i) => (
            <div key={i} className="flex flex-wrap">
              <span className="font-bold text-purple-400 mr-2">{pluginName}:</span>
              <span className="text-teal-300">{valueText}</span>
            </div>
          ))
        ) : (
          <span className="text-gray-500 italic">No plugins detected</span>
        );
      })()}
    </div>
  </div> */}
  <div className="modal-section-content">
  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">

    {/* Host */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Host</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_tls_host || subdomain.httpx?.httpx_tls_host || 'N/A'}</div>
    </div>

    {/* Page Title */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Page Title</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_title || subdomain.httpx?.httpx_title || 'N/A'}</div>
    </div>

    {/* Port */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Port</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_tls_port || subdomain.httpx?.httpx_tls_port || 'N/A'}</div>
    </div>

    {/* Web Server */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Web Server</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_webserver || subdomain.httpx?.httpx_webserver || subdomain.https?.[2] || 'N/A'}</div>
    </div>

    {/* Technologies */}
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Technologies</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-2">
        {(() => {
          const seen = new Set<string>();
          const push = (v?: unknown) => {
            if (!v) return;
            if (Array.isArray(v)) return v.forEach(x => { if (typeof x === 'string' && x.trim()) seen.add(x.trim()); });
            if (typeof v === 'string' && v.trim()) return seen.add(v.trim());
            if (typeof v === 'object' && v !== null) return Object.keys(v).forEach(k => { if (k && k.trim()) seen.add(k.trim()); });
          };

          push(subdomain.httpx_tech);
          push((subdomain as any).technology);
          push((subdomain as any).technologies);
          push(subdomain.httpx_webserver || subdomain.httpx?.httpx_webserver);
          push((subdomain as any).webserver);
          if ((subdomain as any).httpx && typeof (subdomain as any).httpx === 'object') {
            push(((subdomain as any).httpx as any).httpx_tech);
            push(((subdomain as any).httpx as any).httpx_webserver);
          }
          if ((subdomain as any).whatweb && typeof (subdomain as any).whatweb === 'object') push((subdomain as any).whatweb.plugins);

          const arr = Array.from(seen);
          if (arr.length > 0) return arr.map((t, idx) => (
            <span key={idx} className="px-3 py-1 bg-indigo-500/20 text-indigo-200 border border-indigo-500/30 rounded-full text-xs">{t}</span>
          ));

          const fallback = subdomain.httpx_webserver || (subdomain as any).webserver || subdomain.https?.[2];
          if (fallback) return <span className="px-3 py-1 bg-indigo-500/10 text-indigo-200 border border-indigo-500/20 rounded-full text-xs">{fallback}</span>;

          return <span className="text-gray-400 text-sm">N/A</span>;
        })()}
      </div>
    </div>

    {/* Wildcard Certificate */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Wildcard Certificate</div>
      <div className="modal-grid-value text-primary">
        {String(subdomain.httpx_tls_wildcard_certificate || subdomain.httpx?.httpx_tls_wildcard_certificate) === 'true' ? 'Yes' : 'No'}
      </div>
    </div>

    {/* Subject CN */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Subject CN</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_tls_subject_cn || subdomain.httpx?.httpx_tls_subject_cn || subdomain.cert_details?.subject_common_name || subdomain.cert?.[2] || 'N/A'}</div>
    </div>

    {/* Subject Alt Names */}
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Subject Alt Names</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-2">
        {(() => {
          const altNames = subdomain.httpx_tls_subject_an || subdomain.httpx?.httpx_tls_subject_an;
          return Array.isArray(altNames) && altNames.length > 0 ? (
            altNames.map((an, idx) => (
              <span
                key={idx}
                className="px-3 py-1 bg-blue-500/20 text-blue-200 border border-blue-500/30 rounded-full text-xs"
              >
                {an}
              </span>
            ))
          ) : (
            <span className="text-gray-400 text-sm">N/A</span>
          );
        })()}
      </div>
    </div>

    {/* Issuer CN */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Issuer CN</div>
      <div className="modal-grid-value text-primary">{subdomain.httpx_tls_issuer_cn || subdomain.httpx?.httpx_tls_issuer_cn || subdomain.cert_details?.issuer_common_name || 'N/A'}</div>
    </div>

    {/* Issuer Org */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Issuer Org</div>
      <div className="modal-grid-value text-primary flex flex-wrap gap-2">
        {(() => {
          const issuerOrg = subdomain.httpx_tls_issuer_org || subdomain.httpx?.httpx_tls_issuer_org;
          return Array.isArray(issuerOrg) && issuerOrg.length > 0 ? (
            issuerOrg.map((org, idx) => (
              <span
                key={idx}
                className="px-3 py-1 bg-blue-500/20 text-blue-200 border border-blue-500/30 rounded-full text-xs"
              >
                {org}
              </span>
            ))
          ) : (
            <span className="text-gray-400 text-sm">N/A</span>
          );
        })()}
      </div>
    </div>

    {/* Validity Period */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Valid From</div>
      <div className="modal-grid-value text-primary">
        {subdomain.httpx_tls_not_before || subdomain.httpx?.httpx_tls_not_before || subdomain.cert_details?.valid_from || 'N/A'}
      </div>
    </div>

    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Valid To</div>
      <div className="modal-grid-value text-primary">
        {subdomain.httpx_tls_not_after || subdomain.httpx?.httpx_tls_not_after || subdomain.cert_details?.valid_to || subdomain.cert?.[1] || 'N/A'}
      </div>
    </div>

    {/* TLS Version */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">TLS Version</div>
      <div className="modal-grid-value text-primary">
        {subdomain.tls_version || subdomain.httpx_tls_version || subdomain.httpx?.httpx_tls_version || 'N/A'}
      </div>
    </div>

    {/* Cipher */}
    <div className="modal-grid-item">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Cipher</div>
      <div className="modal-grid-value text-primary">
        {subdomain.httpx_tls_cipher || subdomain.httpx?.httpx_tls_cipher || 'N/A'}
      </div>
    </div>

    {/* Fingerprint Hashes */}
    <div className="modal-grid-item md:col-span-2">
      <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Fingerprint Hashes</div>
      <div className="modal-grid-value text-primary flex flex-col gap-1">
        {(() => {
          const fingerprint = subdomain.httpx_tls_fingerprint_hash || subdomain.httpx?.httpx_tls_fingerprint_hash;
          return fingerprint ? (
            <>
              <div><span className="font-bold">MD5:</span> {fingerprint.md5 || 'N/A'}</div>
              <div><span className="font-bold">SHA1:</span> {fingerprint.sha1 || 'N/A'}</div>
              <div><span className="font-bold">SHA256:</span> {fingerprint.sha256 || 'N/A'}</div>
            </>
          ) : (
            <span className="text-gray-400 text-sm">N/A</span>
          );
        })()}
      </div>
    </div>

  </div>
</div>
</div>


<div className="modal-section">
  <h3 className="modal-section-title text-red-500 text-xl font-bold">
    &gt;&gt; Security Alerts (ZAP)
  </h3>
  <div className="modal-section-content">
    <div className="bg-black p-4 rounded-md text-gray-200 font-mono text-sm space-y-4 border border-gray-700 shadow-lg">
      {(() => {
        // Check multiple possible ZAP data structures
        const zapAlerts = subdomain.zap_alerts || 
                         (subdomain as any).zap?.alerts || 
                         [];
        
        if (!zapAlerts || zapAlerts.length === 0) {
          return (
            <div className="text-center py-4">
              <span className="text-green-500">✓ No security vulnerabilities found</span>
              <p className="text-xs text-gray-600 mt-2">
                {(subdomain as any).zap ? 'ZAP scan completed successfully' : 'ZAP scan not yet run'}
              </p>
            </div>
          );
        }
        
        return zapAlerts.map((alert: any, idx: number) => {
          const isExpanded = expandedAlerts[idx] || false;
          
          const toggleAlert = () => {
            setExpandedAlerts(prev => ({
              ...prev,
              [idx]: !prev[idx]
            }));
          };

          return (
            <div key={idx} className="border border-purple-400 rounded-lg bg-gray-900">
              <div 
                className="flex items-center justify-between p-3 cursor-pointer hover:bg-gray-800 transition-colors"
                onClick={toggleAlert}
              >
                <div className="flex items-center gap-3">
                  <span className="text-yellow-400">⚠</span>
                  <span className="font-bold text-purple-400">{alert.alert}</span>
                  <span className={
                    alert.risk === "Low" ? "text-green-400 font-bold text-xs px-2 py-1 bg-green-900 rounded" :
                    alert.risk === "Medium" ? "text-yellow-400 font-bold text-xs px-2 py-1 bg-yellow-900 rounded" :
                    alert.risk === "High" ? "text-red-400 font-bold text-xs px-2 py-1 bg-red-900 rounded" : 
                    "text-gray-400 font-bold text-xs px-2 py-1 bg-gray-800 rounded"
                  }>
                    {alert.risk}
                  </span>
                </div>
                <span className="text-gray-400 text-lg">
                  {isExpanded ? '▼' : '▶'}
                </span>
              </div>

              {isExpanded && (
                <div className="px-3 pb-3 space-y-2 text-xs border-t border-gray-700">
                  <div className="flex flex-wrap mt-2">
                    <span className="font-bold text-teal-300 mr-2">URL:</span>
                    <span className="text-blue-300 break-all">{alert.url}</span>
                  </div>

                  <div className="flex flex-wrap">
                    <span className="font-bold text-teal-300 mr-2">Description:</span>
                    <span className="text-gray-300">{alert.description}</span>
                  </div>

                  <div className="flex flex-wrap">
                    <span className="font-bold text-teal-300 mr-2">Solution:</span>
                    <span className="text-gray-300">{alert.solution}</span>
                  </div>

                  {alert.reference && (
                    <div className="flex flex-wrap">
                      <span className="font-bold text-teal-300 mr-2">References:</span>
                      <div className="flex flex-col gap-1">
                        {alert.reference.split('\n').map((ref: string, refIdx: number) => (
                          <span key={refIdx} className="text-blue-300 break-all">{ref}</span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        });
      })()}
    </div>
  </div>
</div>
{/* 
          <div className="modal-section">
  <h3 className="modal-section-title text-green-500 text-xl font-bold">&gt;&gt; DNSDumpster Details</h3>
  <div className="modal-section-content">
    <div className="grid grid-cols-2 gap-4"> */}
      
      {/* A Records
      <div className="modal-grid-item">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">A Records</div>
        <div className="modal-grid-value text-primary flex flex-wrap gap-2 min-h-[1.5rem]">
          {subdomain.dnsdumpster?.a_records?.length ? (
            subdomain.dnsdumpster.a_records.map((record, i) => (
              <span
                key={i}
                className="px-2 py-1 text-xs rounded-full bg-teal-500/20 text-teal-300 border border-teal-500/30"
              >
                {record}
              </span>
            ))
          ) : (
            <span className="text-muted-foreground">—</span>
          )}
        </div>
      </div> */}

      {/* MX Records
      <div className="modal-grid-item">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">MX Records</div>
        <div className="modal-grid-value text-primary flex flex-wrap gap-2 min-h-[1.5rem]">
          {subdomain.dnsdumpster?.mx_records?.length ? (
            subdomain.dnsdumpster.mx_records.map((record, i) => (
              <span
                key={i}
                className="px-2 py-1 text-xs rounded-full bg-teal-500/20 text-teal-300 border border-teal-500/30"
              >
                {record}
              </span>
            ))
          ) : (
            <span className="text-muted-foreground">—</span>
          )}
        </div>
      </div> */}

      {/* You can add NS Records, CNAME Records, etc. the same way */}
      
    {/* </div>
  </div>
</div> */}

<div className="modal-section">
  <h3 className="modal-section-title text-green-500 text-xl font-bold">&gt;&gt; DNS Details</h3>
  <div className="modal-section-content">
    <div className="grid grid-cols-2 gap-4">

      {/* Domain Scanned */}
      <div className="modal-grid-item">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Domain</div>
        <div className="modal-grid-value text-primary">{subdomain.domain || subdomain.name || (subdomain as any).subdomain || '—'}</div>
      </div>

      {/* Time Recorded - use dnsx timestamp if mxtoolbox not available */}
      <div className="modal-grid-item">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Scan Time</div>
        <div className="modal-grid-value text-primary">
          {subdomain.mxtoolbox?.TimeRecorded || (subdomain as any).dnsx_timestamp || subdomain.lastSeen || '—'}
        </div>
      </div>

      {/* Time To Complete */}
      <div className="modal-grid-item">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Scan Duration (ms)</div>
        <div className="modal-grid-value text-primary">{subdomain.mxtoolbox?.TimeToComplete ? subdomain.mxtoolbox.TimeToComplete + "s" : '—'}</div>
      </div>

      {/* Reporting Name Server - use dnsx resolver if available */}
      <div className="modal-grid-item">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Reporting NS</div>
        <div className="modal-grid-value text-primary">
          {subdomain.mxtoolbox?.ReportingNameServer || 
           ((subdomain as any).dnsx_resolver && Array.isArray((subdomain as any).dnsx_resolver) ? 
            (subdomain as any).dnsx_resolver[0] : '—')}
        </div>
      </div>

      {/* Failures */}
     {/* Information */}
<div className="modal-grid-item col-span-2">
  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Warnings</div>
  <div className="modal-grid-value text-primary flex flex-col gap-4">
    {subdomain.mxtoolbox?.Warnings?.length ? (
      subdomain.mxtoolbox.Warnings.map((warning, i) => (
        <div
          key={i}
          className="relative p-4 bg-gradient-to-br from-purple-900/10 to-purple-800/10 border border-purple-500/20 rounded-xl shadow-md overflow-hidden"
        >
          {/* <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-purple-500/20 to-blue-500/20 blur-xl -z-10" /> */}
        <div className="absolute inset-0 rounded-xl bg-black blur-xl -z-10" />

          <div className="flex items-center gap-2 mb-2">
            <AlertTriangle className="w-5 h-5 text-yellow-400" />
            <span className="modal-grid-value text-primary">{warning.Name}</span>
          </div>

          {warning.AdditionalInfo?.length ? (
            <ul className="pl-6 space-y-1 text-sm text-white/80 list-disc">
              {warning.AdditionalInfo.map((info, j) => (
                <li key={j} className="flex items-start gap-2">
                  {/* <Info className="w-4 h-4 text-cyan-400 shrink-0 mt-[2px]" /> */}
                  <span>{info}</span>
                </li>
              ))}
            </ul>
          ) : (
            <span className="text-sm text-muted-foreground">No additional info</span>
          )}
        </div>
      ))
    ) : (
      <span className="text-muted-foreground">—</span>
    )}
  </div>
</div>
<div className="modal-grid-item col-span-2">
  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Information</div>
  <div className="modal-grid-value text-primary flex flex-col gap-4">
    {Array.isArray(subdomain.mxtoolbox?.Information) && subdomain.mxtoolbox.Information.length > 0 ? (
      subdomain.mxtoolbox.Information.map((info, i) => (
        <div
          key={i}
          className="rounded-md border border-gray-700 bg-black p-4 text-sm font-mono text-gray-200 shadow-lg space-y-1"
        >
          <div><span className="font-bold text-purple-400">Type:</span> <span className="text-teal-300">{info.Type}</span></div>
          <div><span className="font-bold text-purple-400">Domain Name:</span> <span className="text-teal-300">{info["Domain Name"]}</span></div>
          <div><span className="font-bold text-purple-400">IP Address:</span> <span className="text-teal-300">{info["IP Address"]}</span></div>
          <div><span className="font-bold text-purple-400">TTL:</span> <span className="text-teal-300">{info.TTL}</span></div>
          <div><span className="font-bold text-purple-400">Status:</span> <span className="text-teal-300">{info.Status}</span></div>
          <div><span className="font-bold text-purple-400">Time:</span> <span className="text-teal-300">{info["Time (ms)"]}</span></div>
          <div><span className="font-bold text-purple-400">Auth:</span> <span className="text-teal-300">{info.Auth}</span></div>
          <div><span className="font-bold text-purple-400">Parent:</span> <span className="text-teal-300">{info.Parent}</span></div>
          <div><span className="font-bold text-purple-400">Local:</span> <span className="text-teal-300">{info.Local}</span></div>
          <div><span className="font-bold text-purple-400">ASN:</span> <span className="text-teal-300">{info.Asn}</span></div>
          <div><span className="font-bold text-purple-400">IPv6:</span> <span className="text-teal-300">{info.IsIPv6}</span></div>
        </div>
      ))
    ) : (subdomain as any).dnsx_host || (subdomain as any).dnsx_a ? (
      <div className="rounded-md border border-gray-700 bg-black p-4 text-sm font-mono text-gray-200 shadow-lg space-y-1">
        <div><span className="font-bold text-purple-400">Host:</span> <span className="text-teal-300">{(subdomain as any).dnsx_host || '—'}</span></div>
        <div><span className="font-bold text-purple-400">A Records:</span> <span className="text-teal-300">{Array.isArray((subdomain as any).dnsx_a) ? (subdomain as any).dnsx_a.join(', ') : '—'}</span></div>
        <div><span className="font-bold text-purple-400">TTL:</span> <span className="text-teal-300">{(subdomain as any).dnsx_ttl || '—'}</span></div>
        <div><span className="font-bold text-purple-400">Status Code:</span> <span className="text-teal-300">{(subdomain as any).dnsx_status_code || '—'}</span></div>
        <div><span className="font-bold text-purple-400">Timestamp:</span> <span className="text-teal-300">{(subdomain as any).dnsx_timestamp || '—'}</span></div>
      </div>
    ) : (
      <span className="text-muted-foreground">—</span>
    )}
  </div>
</div>




      {/* Failed Tests (Actual Issues) */}
      <div className="modal-grid-item col-span-2">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Failed Tests</div>
        <div className="modal-grid-value text-primary flex flex-col gap-2">
          {subdomain.mxtoolbox?.Failed?.length ? (
            subdomain.mxtoolbox.Failed.map((failure, i) => (
              <div
                key={i}
                className="p-3 bg-red-900/20 border border-red-500/30 rounded-lg"
              >
                <div className="flex items-center gap-2 mb-1">
                  <AlertTriangle className="w-4 h-4 text-red-400" />
                  <span className="text-sm font-semibold text-red-300">{failure.Name}</span>
                </div>
                {failure.Info && (
                  <p className="text-xs text-gray-400 ml-6">{failure.Info}</p>
                )}
              </div>
            ))
          ) : (
            <span className="text-green-400">All tests passed ✓</span>
          )}
        </div>
      </div>

      {/* Passed Tests */}
      <div className="modal-grid-item col-span-2">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Passed Tests</div>
        <div className="modal-grid-value text-primary flex flex-wrap gap-2">
          {subdomain.mxtoolbox?.Passed?.length ? (
            subdomain.mxtoolbox.Passed.map((test, i) => (
              <span
                key={i}
                className="px-2 py-1 text-xs rounded-full bg-green-500/20 text-green-300 border border-green-500/30"
              >
                {test.Name}
              </span>
            ))
          ) : (
            <span className="text-gray-400">
              {subdomain.mxtoolbox?.Failed?.length 
                ? "No DNS service tests passed (normal for web-only domains)"
                : "No test results available"}
            </span>
          )}
        </div>
      </div>

      {/* Actual Timeouts/Connection Issues */}
      <div className="modal-grid-item col-span-2">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Connection Issues</div>
        <div className="modal-grid-value text-primary flex flex-wrap gap-2">
          {subdomain.mxtoolbox?.ActualTimeouts?.length ? (
            subdomain.mxtoolbox.ActualTimeouts.map((issue, i) => (
              <div
                key={i}
                className="p-2 bg-yellow-900/20 border border-yellow-500/30 rounded-lg text-sm"
              >
                <span className="text-yellow-300">{issue.Name}</span>
              </div>
            ))
          ) : (
            <span className="text-green-400">No connection issues ✓</span>
          )}
        </div>
      </div>

      {/* DNS Lookup Transcript */}
      <div className="modal-grid-item col-span-2">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">DNS Lookup Transcript</div>
        <div className="modal-grid-value text-primary flex flex-col gap-2">
          {subdomain.mxtoolbox?.Transcript?.length ? (
            subdomain.mxtoolbox.Transcript.map((step, i) => (
              <div
                key={i}
                className="p-3 bg-gray-900/50 border border-gray-700 rounded-lg font-mono text-xs"
              >
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-purple-400">Depth {step.Depth}</span>
                  <span className="text-gray-500">→</span>
                  <span className="text-teal-300">{step.ServerName}</span>
                  <span className="text-gray-400">({step.ServerIP})</span>
                </div>
                <div className="ml-4 space-y-1">
                  <div><span className="text-gray-500">Auth:</span> <span className="text-cyan-300">{step.Authoritative}</span></div>
                  <div><span className="text-gray-500">Time:</span> <span className="text-cyan-300">{step.ElapsedTime}</span></div>
                  <div><span className="text-gray-500">Result:</span> <span className="text-green-300">{step.Result}</span></div>
                  {step.Answers && (
                    <div className="text-gray-400 text-xs mt-1 break-all">{step.Answers}</div>
                  )}
                </div>
              </div>
            ))
          ) : (
            <span className="text-muted-foreground">—</span>
          )}
        </div>
      </div>

   
      <div className="modal-grid-item col-span-2">
        <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Related Lookups</div>
        <div className="modal-grid-value text-primary flex flex-col gap-1">
          {subdomain.mxtoolbox?.RelatedLookups?.length ? (
            subdomain.mxtoolbox.RelatedLookups.map((lookup, i) => (
              <a
                key={i}
                href={lookup.Url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-cyan-400 underline hover:text-cyan-300"
              >
                {lookup.Name}
              </a>
            ))
          ) : (
            <span className="text-muted-foreground">—</span>
          )}
        </div>
      </div>
          

{/* <div className="modal-grid-item col-span-2">
  <div className="modal-grid-label text-[#BF40BF] text-lg font-mono">Warnings</div>
  <div className="modal-grid-value text-primary flex flex-col gap-4">
    {subdomain.mxtoolbox?.Warnings?.length ? (
      subdomain.mxtoolbox.Warnings.map((warning, i) => (
        <div
          key={i}
          className="relative group p-4 bg-gradient-to-br from-purple-900/10 to-purple-800/10 border border-purple-500/20 rounded-xl shadow-md overflow-hidden transition-all duration-500 hover:scale-[1.02] hover:border-purple-500/50 hover:shadow-purple-500/20"
        >
          <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-purple-500/20 to-blue-500/20 opacity-0 group-hover:opacity-100 transition-opacity duration-500 blur-xl -z-10" />

          <div className="flex items-center gap-2 mb-2">
            <AlertTriangle className="w-5 h-5 text-yellow-400" />
            <span className="text-sm font-semibold text-purple-200">{warning.Name}</span>
          </div>

          {warning.AdditionalInfo?.length ? (
            <ul className="pl-6 space-y-1 text-sm text-white/80 list-disc">
              {warning.AdditionalInfo.map((info, j) => (
                <li key={j} className="flex items-start gap-2">
                  <Info className="w-4 h-4 text-cyan-400 shrink-0 mt-[2px]" />
                  <span>{info}</span>
                </li>
              ))}
            </ul>
          ) : (
            <span className="text-sm text-muted-foreground">No additional info</span>
          )}
        </div>
      ))
    ) : (
      <span className="text-muted-foreground">—</span>
    )}
  </div>
</div> */}





    </div>
  </div>
</div>


        </div>
      </div>
    </div>
  );
}