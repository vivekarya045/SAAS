import { useEffect, useState, useRef } from 'react';
import mapboxgl from 'mapbox-gl';
import 'mapbox-gl/dist/mapbox-gl.css';
import { 
  X, Globe, Shield, Clock, CheckCircle2, AlertCircle, XCircle, 
  Circle, RefreshCw, AlertTriangle 
} from 'lucide-react';
import PDFDownloadButton from './PDFDownloadButton';
import type { Subdomain } from '../../types/subdomain';

interface SubdomainDetailsProps {
  subdomain: Subdomain;
  onClose: () => void;
}

// Mapbox configuration
mapboxgl.accessToken = 'pk.eyJ1IjoicmFodWwxMjM0amkiLCJhIjoiY20xdXFyOWloMDNxbTJqczdwMGYxbDRqeiJ9.vyf3dcUVhcM8a5R_K5VC-A';

export default function SubdomainDetails({ subdomain, onClose }: SubdomainDetailsProps) {
  // State management
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [ports, setPorts] = useState(subdomain.nmap?.open_ports || []);
  const [location, setLocation] = useState<{ lat: number; lng: number } | null>(null);
  const [expandedAlerts, setExpandedAlerts] = useState<Record<number, boolean>>({});
  
  // Refs
  const mapContainer = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<mapboxgl.Map | null>(null);

  // Helper function to get value from either flat or nested structure
  const getValue = (flatKey: string, nestedPath?: string[], fallback: any = 'N/A') => {
    // Try flat structure first (Knockpy format)
    if ((subdomain as any)[flatKey]) return (subdomain as any)[flatKey];
    
    // Try nested structure (Subfinder format)
    if (nestedPath && subdomain.httpx) {
      let value: any = subdomain.httpx;
      for (const key of nestedPath) {
        value = value?.[key];
        if (!value) break;
      }
      if (value) return value;
    }
    
    return fallback;
  };

  // Status icon helper
  const getStatusIcon = (status?: number) => {
    if (!status) return null;
    if (status >= 200 && status < 300) return <CheckCircle2 className="text-green-500" size={20} />;
    if (status >= 300 && status < 400) return <AlertCircle className="text-yellow-500" size={20} />;
    return <XCircle className="text-red-500" size={20} />;
  };

  // Status badge helper
  const getStatusBadge = (status?: number | null) => {
    if (typeof status !== 'number' || isNaN(status)) {
      return (
        <span className="inline-flex items-center px-3 py-0.5 rounded-full text-xs font-semibold bg-zinc-700 text-zinc-300 border border-zinc-500">
          N/A
        </span>
      );
    }

    const colorMap = {
      green: 'bg-emerald-600 text-emerald-100 border-emerald-500',
      yellow: 'bg-yellow-500 text-yellow-50 border-yellow-400',
      red: 'bg-rose-600 text-rose-100 border-rose-500',
    };

    const color = status >= 200 && status < 300 ? 'green' : status >= 300 && status < 400 ? 'yellow' : 'red';

    return (
      <span className={`inline-flex items-center px-3 py-0.5 rounded-full text-xs font-semibold border ${colorMap[color]}`}>
        {status}
      </span>
    );
  };

  // SSL status helper
  const getSSLStatus = () => {
    const isSecure = subdomain.cert?.[0];
    return (
      <span className="flex items-center gap-1">
        <Shield className={isSecure ? 'text-green-500' : 'text-red-500'} size={16} />
        <span className={isSecure ? 'text-green-500' : 'text-red-500'}>
          {isSecure ? 'Secure' : 'Insecure'}
        </span>
      </span>
    );
  };

  // Fetch ports from database
  const fetchPorts = async () => {
    try {
      const res = await fetch(`http://127.0.0.1:5000/api/getPorts?subdomain=${subdomain.domain}`);
      const data = await res.json();
      setPorts(data.open_ports || []);
    } catch (err) {
      console.error('Error fetching ports:', err);
    }
  };

  // Run Nmap scan
  const handleNmapScan = async () => {
    setLoading(true);
    try {
      const response = await fetch('http://localhost:5000/api/scan_subdomain', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ subdomain: subdomain.domain }),
      });

      const data = await response.json();
      if (data.nmap?.open_ports) {
        setPorts(data.nmap.open_ports);
      }
    } catch (error) {
      console.error('Nmap scan error:', error);
    } finally {
      setLoading(false);
    }
  };

  // Refresh ports
  const refreshPorts = async () => {
    setRefreshing(true);
    try {
      await fetchPorts();
    } catch (err) {
      console.error('Error refreshing ports:', err);
    } finally {
      setRefreshing(false);
    }
  };

  // Toggle alert expansion
  const toggleAlert = (idx: number) => {
    setExpandedAlerts(prev => ({ ...prev, [idx]: !prev[idx] }));
  };

  // Fetch geolocation on mount
  useEffect(() => {
    const firstIP = subdomain.ip?.[0];
    if (!firstIP) return;

    const fetchLocation = async () => {
      try {
        const response = await fetch(`http://ip-api.com/json/${firstIP}`);
        const data = await response.json();
        setLocation({ lat: data.lat, lng: data.lon });
      } catch (error) {
        console.error('Error fetching location:', error);
      }
    };

    fetchLocation();
  }, [subdomain]);

  // Initialize map
  useEffect(() => {
    if (!location || !mapContainer.current || mapInstance.current) return;

    mapInstance.current = new mapboxgl.Map({
      container: mapContainer.current,
      style: 'mapbox://styles/mapbox/streets-v11',
      center: [location.lng, location.lat],
      zoom: 8,
    });

    new mapboxgl.Marker()
      .setLngLat([location.lng, location.lat])
      .addTo(mapInstance.current);
  }, [location]);

  // Fetch ports on mount if not available
  useEffect(() => {
    if (!subdomain.nmap?.open_ports?.length) {
      fetchPorts();
    } else {
      setPorts(subdomain.nmap.open_ports);
    }
  }, [subdomain]);

  // Add/remove modal-open class on body
  useEffect(() => {
    document.body.classList.add('modal-open');
    return () => document.body.classList.remove('modal-open');
  }, []);

    return (
      <div className="modal-overlay" onClick={onClose}>
        <div className="modal-panel" onClick={e => e.stopPropagation()}>
          {/* Component content goes here */}
        </div>
      </div>
    );
  }