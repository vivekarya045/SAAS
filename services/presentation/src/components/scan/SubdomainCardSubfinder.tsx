import { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Globe,
  Shield,
  Server,
  CircleDot,
  ShieldCheck,
  ShieldX
} from 'lucide-react';
import type { SubdomainSubfinder } from '../../types/subdomain';
import SubdomainDetailsSubfinder from './subdomainDetailsSubfinder';

// 🟢 For Subfinder card
interface SubdomainCardPropsSubfinder {
  subdomain: SubdomainSubfinder;
  onSelect: () => void;
}

export function SubdomainCardSubfinder({ subdomain }: SubdomainCardPropsSubfinder) {
  const [showDetails, setShowDetails] = useState(false);
  
  const isNxdomain = subdomain.nxdomain === true || (subdomain.httpx_status_code === 0 && (!subdomain.dnsx_a || subdomain.dnsx_a.length === 0) && (!subdomain.httpx_a || subdomain.httpx_a.length === 0));
  const openPorts = subdomain.open_ports || subdomain.nmap?.open_ports || [];
  const vulnCount = subdomain.vulnerabilities?.length || 0;
  const cveCount = (() => {
    const directCves = new Set<string>(subdomain.cves || []);
    if (Array.isArray(subdomain.vulnerabilities)) {
      for (const v of subdomain.vulnerabilities) {
        if (Array.isArray(v.cves)) {
          for (const c of v.cves) { if (c) directCves.add(c); }
        }
      }
    }
    return directCves.size || subdomain.total_cves || 0;
  })();
  
  // IP addresses: prefer dnsx_a, fallback to httpx_a
  const ipAddresses = (subdomain.dnsx_a?.length ? subdomain.dnsx_a : subdomain.httpx_a) || [];
  
  // ✅ Tech Stack: Try multiple sources with better fallbacks
  const webserverName = (subdomain.httpx_webserver || '').trim().toLowerCase();
  const allTechs = [
    ...(subdomain.httpx_tech || []),
    ...(subdomain.technologies || [])
  ].filter((tech, index, arr) => arr.indexOf(tech) === index);
  // Smart filter: hide webserver ONLY if other techs exist; keep it if it's the only tech
  const filteredTechs = allTechs.filter(t => t.trim().toLowerCase() !== webserverName);
  const techList = filteredTechs.length > 0 ? filteredTechs : allTechs;
  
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

  // 🔴 Risk analysis data from props (embedded in subdomain data from backend)
  
  const getBorderColorClass = () => {
    if (isNxdomain) return 'border-2 border-slate-500/50 opacity-60';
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
                {isNxdomain ? (
                  <span className="px-3 py-1 text-xs rounded-full bg-slate-500/20 text-slate-400 border border-slate-500/30">
                    NXDOMAIN
                  </span>
                ) : ipAddresses.length > 0 ? (
                  <>
                    <span className="px-3 py-1 text-xs rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30 break-all">
                      {ipAddresses[0]}
                    </span>
                    {ipAddresses.length > 1 && (
                      <span className="px-3 py-1 text-xs rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30">
                        +{ipAddresses.length - 1} ip
                      </span>
                    )}
                  </>
                ) : (
                  <span className="text-xs text-slate-500">No IPs resolved</span>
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

          {/* SQLMap + WPScan Status */}
          {(subdomain.sqlmap || subdomain.wpscan) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* SQLMap */}
              <div className={`rounded-lg border p-3 ${
                subdomain.sqlmap?.injectable_params?.length
                  ? 'border-red-500/50 bg-red-500/10'
                  : subdomain.sqlmap?.skipped
                  ? 'border-gray-500/30 bg-gray-500/10'
                  : 'border-green-500/30 bg-green-500/10'
              }`}>
                <div className="text-xs text-gray-300 mb-1">SQLMap</div>
                {subdomain.sqlmap ? (
                  subdomain.sqlmap.skipped ? (
                    <div className="text-sm text-gray-400">Skipped — No param URLs</div>
                  ) : subdomain.sqlmap.injectable_params?.length ? (
                    <div className="text-sm font-bold text-red-300">
                      {subdomain.sqlmap.injectable_params.length} Injectable Params
                    </div>
                  ) : (
                    <div className="text-sm text-green-300">No Injections Found</div>
                  )
                ) : (
                  <div className="text-sm text-gray-500">Not Scanned</div>
                )}
              </div>

              {/* WPScan */}
              <div className={`rounded-lg border p-3 ${
                subdomain.wpscan?.is_wordpress
                  ? 'border-blue-500/30 bg-blue-500/10'
                  : 'border-gray-500/30 bg-gray-500/10'
              }`}>
                <div className="text-xs text-gray-300 mb-1">WPScan</div>
                {subdomain.wpscan ? (
                  subdomain.wpscan.skipped ? (
                    <div className="text-sm text-gray-400">Skipped — Not WordPress</div>
                  ) : subdomain.wpscan.is_wordpress ? (
                    <div className="text-sm text-blue-300">
                      WordPress {subdomain.wpscan.wp_version ? `v${subdomain.wpscan.wp_version}` : 'Detected'}
                    </div>
                  ) : (
                    <div className="text-sm text-gray-400">Not WordPress</div>
                  )
                ) : (
                  <div className="text-sm text-gray-500">Not Scanned</div>
                )}
              </div>
            </div>
          )}

          {/* WAF + Response Headers Summary */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className={`rounded-lg border p-3 ${
              subdomain.waf && subdomain.waf !== 'None'
                ? 'border-orange-500/30 bg-orange-500/10'
                : 'border-cyan-500/30 bg-cyan-500/10'
            }`}>
              <div className="text-xs text-gray-300 mb-1">WAF Detection</div>
              <div className={`text-sm font-semibold ${
                subdomain.waf && subdomain.waf !== 'None'
                  ? 'text-orange-300'
                  : 'text-cyan-300'
              }`}>
                🛡️ {subdomain.waf && subdomain.waf !== 'None' ? subdomain.waf : 'None Detected'}
              </div>
            </div>

            <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 p-3">
              <div className="text-xs text-gray-300 mb-1">Response Headers</div>
              {subdomain.response_headers && Object.keys(subdomain.response_headers).length > 0 ? (
                <div className="text-sm text-cyan-300">
                  {Object.keys(subdomain.response_headers).length} headers
                  {(subdomain.response_headers as any)?.server && (
                    <span className="ml-2 text-xs text-gray-400">
                      ({(subdomain.response_headers as any).server})
                    </span>
                  )}
                </div>
              ) : (
                <div className="text-sm text-gray-400">No headers captured</div>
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
                {isNxdomain ? 'N/A (NXDOMAIN)' : locationLabel || 'N/A'}
              </div>
            </div>
          </div>

          {/* 🧠 Risk Score */}
          {subdomain.risk_analysis && (
            <div className="grid grid-cols-1 gap-4">
              <div className={`rounded-lg border-2 p-3 ${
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
                  <span className="text-xs font-semibold">Risk Score</span>
                  <span className="text-xl font-bold">{subdomain.risk_analysis.risk_score || 0}</span>
                </div>
                <div className={`w-full bg-slate-700 rounded-full h-2 overflow-hidden`}>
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
                  <span className="text-xs opacity-70">Level</span>
                  <span className="text-xs font-bold">
                    {subdomain.risk_analysis.risk_level || 'MINIMAL'}
                  </span>
                </div>
              </div>
            </div>
          )}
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
