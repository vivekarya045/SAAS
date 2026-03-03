import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  Globe,
  Shield,
  Server,
  CircleDot,
  ShieldCheck,
  ShieldX,
  AlertTriangle,
  Zap,
  Loader
} from 'lucide-react';
import type { SubdomainSubfinder } from '../../types/subdomain';
import SubdomainDetailsSubfinder from './subdomainDetailsSubfinder';

// 🟢 For Subfinder card
interface SubdomainCardPropsSubfinder {
  subdomain: SubdomainSubfinder;
  onSelect: () => void;
}

interface RiskAnalysis {
  identified_risks?: string[];
  recommended_fixes?: string[];
  risk_score?: number;
  summary?: string;
}

export function SubdomainCardSubfinder({ subdomain, onSelect }: SubdomainCardPropsSubfinder) {
  const [showDetails, setShowDetails] = useState(false);
  const [riskAnalysis, setRiskAnalysis] = useState<RiskAnalysis | null>(null);
  const [loadingRisk, setLoadingRisk] = useState(false);
  const [riskError, setRiskError] = useState<string | null>(null);
  
  const openPorts = subdomain.open_ports || subdomain.nmap?.open_ports || [];
  const vulnCount = subdomain.vulnerabilities?.length || 0;
  const cveCount = subdomain.cves?.length || subdomain.total_cves || 0;
  
  // ✅ Tech Stack: Try multiple sources with better fallbacks
  const techList = [
    ...(subdomain.httpx_tech || []),
    ...(subdomain.technologies || [])
  ].filter((tech, index, arr) => arr.indexOf(tech) === index); // Remove duplicates
  
  const certIssuer = subdomain.ssl_certificate?.issuer_cn || subdomain.httpx_tls_issuer_cn || '';
  const certSubject = subdomain.ssl_certificate?.subject_cn || subdomain.httpx_tls_subject_cn || '';
  const certExpiry = subdomain.ssl_certificate?.not_after || subdomain.httpx_tls_not_after || '';
  
  // ✅ Location: Format city, country with proper fallbacks
  const locationLabel = (() => {
    const city = subdomain.location?.city;
    const country = subdomain.location?.country;
    
    if (city && country) return `${city}, ${country}`;
    if (city) return city;
    if (country) return country;
    
    // Fallback to IP if no city/country
    return subdomain.location?.ip || subdomain.httpx_a?.[0] || '';
  })();

  const httpStatus = typeof subdomain.httpx_status_code === 'number'
    ? subdomain.httpx_status_code
    : 0;

  // ✅ SSL Validity: Check if certificate expiry date exists AND is not expired
  // NOTE: Don't check httpx_tls_probe_status - it's unreliable (often False even with valid cert)
  const hasValidSSL = (() => {
    // Check if certificate has expiry date (primary check)
    const expiryStr = subdomain.httpx_tls_not_after || subdomain.ssl_certificate?.not_after;
    if (!expiryStr) return false;
    
    try {
      // Parse expiry date and check if it's in the future
      const expiryDate = new Date(expiryStr);
      const now = new Date();
      return expiryDate > now;
    } catch {
      // If date parsing fails, assume invalid
      return false;
    }
  })();

  // 🔴 Fetch risk analysis when component mounts
  useEffect(() => {
    const fetchRiskAnalysis = async () => {
      setLoadingRisk(true);
      setRiskError(null);
      
      try {
        const response = await fetch('/api/analyze-risk', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
          body: JSON.stringify({
            subdomain_data: subdomain
          })
        });
        
        if (response.ok) {
          const data = await response.json();
          if (data.analysis) {
            setRiskAnalysis(data.analysis);
          }
        } else if (response.status === 503) {
          setRiskError('Ollama service unavailable. Please ensure Docker container is running.');
        }
      } catch (error) {
        console.error('Error fetching risk analysis:', error);
        setRiskError('Failed to fetch risk analysis');
      } finally {
        setLoadingRisk(false);
      }
    };
    
    fetchRiskAnalysis();
  }, [subdomain]);

  const getRiskScoreColor = (score?: number) => {
    if (!score) return 'bg-gray-500/20 text-gray-300';
    if (score >= 80) return 'bg-red-500/20 text-red-300';
    if (score >= 60) return 'bg-orange-500/20 text-orange-300';
    if (score >= 40) return 'bg-yellow-500/20 text-yellow-300';
    if (score >= 20) return 'bg-blue-500/20 text-blue-300';
    return 'bg-green-500/20 text-green-300';
  };

  const getRiskScoreBorder = (score?: number) => {
    if (!score) return 'border-gray-500/30';
    if (score >= 80) return 'border-red-500/30';
    if (score >= 60) return 'border-orange-500/30';
    if (score >= 40) return 'border-yellow-500/30';
    if (score >= 20) return 'border-blue-500/30';
    return 'border-green-500/30';
  };

  const getBorderColorClass = () => {
    const status = httpStatus;
    if (status >= 200 && status < 300 && hasValidSSL) {
      return 'border-2 border-emerald-400';
    } else if ((status >= 300 && status < 400) || !hasValidSSL) {
      return 'border-2 border-yellow-400';
    } else {
      return 'border-2 border-red-500';
    }
  };

  const getSSLStatus = () =>
    hasValidSSL ? (
      <ShieldCheck className="text-green-500" size={16} />
    ) : (
      <ShieldX className="text-red-500" size={16} />
    );

  const getHTTPStatusIcon = () => {
    const status = httpStatus;
    if (status >= 200 && status < 300)
      return <CircleDot className="text-green-500" size={16} />;
    if (status >= 300 && status < 400)
      return <CircleDot className="text-yellow-500" size={16} />;
    return <CircleDot className="text-red-500" size={16} />;
  };

  return (
    <>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className={`card shadow-sm bg-black/50 hover:bg-black/60 whitespace-normal overflow-hidden backdrop-blur-sm ${getBorderColorClass()}`}
        onClick={() => {
          setShowDetails(true);
        }}
      >
        <div className="p-6 space-y-6">
          {/* Domain & Status */}
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:gap-4 min-w-0">
            <div className="flex items-center gap-3 flex-grow min-w-0">
              <Globe className="text-primary shrink-0" size={28} />
              <h3 className="text-lg font-mono text-primary tracking-wider truncate">
                {subdomain.subdomain}
              </h3>
            </div>

            <div className="flex items-center gap-6 flex-shrink-0">
              <div className="flex items-center gap-2">
                <span className="text-sm text-primary/70">HTTP</span>
                {getHTTPStatusIcon()}
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm text-primary/70">SSL</span>
                {getSSLStatus()}
              </div>
            </div>
          </div>

          {/* IP & SSL Details */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="flex flex-col gap-3">
              <div className="flex items-center gap-2">
                <Server className="text-purple-400" size={16} />
                <span className="text-sm">IP Addresses</span>
              </div>
              <div className="flex flex-wrap gap-2 overflow-x-auto">
                {Array.isArray(subdomain.dnsx_a) && subdomain.dnsx_a.length > 0 && (
                  <>
                    <span className="px-3 py-1 text-xs rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30 break-all">
                      {subdomain.dnsx_a[0]}
                    </span>
                    {subdomain.dnsx_a.length > 1 && (
                      <span className="px-3 py-1 text-xs rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30">
                        +{subdomain.dnsx_a.length - 1} ip
                      </span>
                    )}
                  </>
                )}
              </div>
            </div>

            <div className="flex flex-col gap-3">
              <div className="flex items-center gap-2">
                <Shield className="text-blue-400" size={16} />
                <span className="text-sm">SSL Validity</span>
              </div>
              <div className="flex items-center gap-2">
                {getSSLStatus()}
                <span className={`text-sm ${hasValidSSL ? 'text-green-300' : 'text-red-300'}`}>
                  {hasValidSSL ? 'Valid' : 'Invalid'}
                </span>
              </div>
            </div>
          </div>

          {/* Summary */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3">
              <div className="text-xs text-emerald-200">Open Ports</div>
              <div className="text-lg font-semibold text-emerald-100">
                {openPorts.length || 0}
              </div>
              {openPorts.length > 0 && (
                <div className="mt-2 text-xs text-emerald-200/80 truncate">
                  {openPorts.slice(0, 6).join(', ')}{openPorts.length > 6 ? '…' : ''}
                </div>
              )}
            </div>

            <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3">
              <div className="text-xs text-red-200">Vulnerabilities</div>
              <div className="text-lg font-semibold text-red-100">
                {vulnCount}
              </div>
              <div className="mt-2 text-xs text-red-200/80">CVEs: {cveCount}</div>
            </div>

            <div className="rounded-lg border border-blue-500/30 bg-blue-500/10 p-3">
              <div className="text-xs text-blue-200">Tech Stack</div>
              <div className="text-lg font-semibold text-blue-100">
                {techList.length || 0}
              </div>
              {techList.length > 0 && (
                <div className="mt-2 text-xs text-blue-200/80 truncate">
                  {techList.slice(0, 4).join(', ')}{techList.length > 4 ? '…' : ''}
                </div>
              )}
            </div>
          </div>

          {/* Certificate + Location */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-lg border border-slate-500/30 bg-slate-500/10 p-3">
              <div className="text-xs text-slate-200">Certificate</div>
              <div className="text-sm text-slate-100 truncate">{certSubject || 'N/A'}</div>
              <div className="text-xs text-slate-300/80 truncate">Issuer: {certIssuer || 'N/A'}</div>
              {certExpiry && (
                <div className="text-xs text-slate-300/80">Expires: {certExpiry}</div>
              )}
            </div>

            <div className="rounded-lg border border-purple-500/30 bg-purple-500/10 p-3">
              <div className="text-xs text-purple-200">Location</div>
              <div className="text-sm text-purple-100">
                {locationLabel || subdomain.location?.ip || 'N/A'}
              </div>
            </div>
          </div>
        </div>
      </motion.div>

      {showDetails && (
        <SubdomainDetailsSubfinder
          subdomain={subdomain}
          onClose={() => setShowDetails(false)}
        />
      )}
    </>
  );
}

export default SubdomainCardSubfinder;
