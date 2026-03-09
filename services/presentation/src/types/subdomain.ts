// // export interface Subdomain {
// //   domain: string;
// //   ip: string[];
// //   http: [number, string, null | string];
// //   https: [number, null | string, string];
// //   cert: [boolean, string, string];
// //   cert_details: {
// //     subject_common_name: string;
// //     issuer_common_name: string;
// //     valid_from: string;
// //     valid_to: string;
// //     serial_number: string;
// //     full_raw: {
// //       subject: [string[][]];
// //       issuer: [string[][]];
// //       version: number;
// //       serialNumber: string;
// //       notBefore: string;
// //       notAfter: string;
// //       subjectAltName: [string[]];
// //       OCSP: string[];
// //       caIssuers: string[];
// //       crlDistributionPoints: string[];
// //     };
// //   };
// // }
// export interface Subdomain {
//   domain: string;
//   ip: string[];
//   http: [number, string, null | string];
//   https: [number, null | string, string];
//   cert: [boolean, string, string];
//   cert_details: {
//     subject_common_name: string;
//     issuer_common_name: string;
//     valid_from: string;
//     valid_to: string;
//     serial_number: string;
//     full_raw: {
//       subject: [string[][]];
//       issuer: [string[][]];
//       version: number;
//       serialNumber: string;
//       notBefore: string;
//       notAfter: string;
//       subjectAltName: [string[]];
//       OCSP: string[];
//       caIssuers: string[];
//       crlDistributionPoints: string[];
//     };
//   };

//   // ✅ New: DNSDumpster results
//   dnsdumpster: {
//     a_records: string[];
//     mx_records: string[];
//     txt_records?: string[];           // Optional additional fields
//     cname_records?: string[];
//     ns_records?: string[];
//   };

//  mxtoolbox: {
//   commandArgument: string;
//   TimeRecorded: string;
//   TimeToComplete: number;
//   ReportingNameServer: string;
//   isEndpoint: boolean;
//   isEmptySubDomain: boolean;
//   mx_records?: string[]; // optional: populated from `Records` or similar
//   failed?: string[];
//   Timeouts?: {
//   ID: number;
//   Name: string;
//   Info: string; // may contain HTML like <p>...</p>
//   Url: string | null;
//   PublicDescription: string | null;
//   IsExcludedByUser: boolean;
// }[];

//   errors?: string[];
//   Warnings?:{
//     Name: string,
//     Info: string
//   }[];
//   Information?: {
//   Type: string;
//   "Domain Name": string;
//   "IP Address": string;
//   TTL: string;
//   Status: string;
//   Time: string;
//   Auth: string;
//   Parent: string;
//   Local: string;
//   Asn: string;
//   IsIPv6: string;
// }[];
//   RelatedLookups?: {
//     Name: string;
//     Url: string;
//     Command: string;
//     CommandArgument: string;
//   }[];
  
// };

// Nmap?: {
//   target: string;
//   open_ports: number[];
// };

//   // ✅ New: Open Ports (from Nmap or similar)
  
// }

export interface Subdomain {
  name: string;
  domain: string;
  ip: string[];
  status: string;
  lastSeen: string;
  firstSeen: string;
  technologies: string[];
  vulnerabilities: Vulnerability[];
  http: [number, string, null | string];
  https: [number, null | string, string];
  cert: [boolean, string?, string?];
  
  // Certificate details
  cert_details?: {
    subject_common_name?: string;
    issuer_common_name?: string;
    valid_from?: string;
    valid_to?: string;
    serial_number?: string;
    full_raw?: any;
  };
  
  // HTTPx fields (flat or nested)
  httpx_title?: string;
  httpx_webserver?: string;
  httpx_tech?: string[];
  httpx_tls_host?: string;
  httpx_tls_port?: number;
  httpx_tls_subject_cn?: string;
  httpx_tls_subject_an?: string[];
  httpx_tls_issuer_cn?: string;
  httpx_tls_issuer_org?: string[];
  httpx_tls_not_before?: string;
  httpx_tls_not_after?: string;
  httpx_tls_version?: string;
  httpx_tls_cipher?: string;
  httpx_tls_wildcard_certificate?: boolean;
  httpx_tls_fingerprint_hash?: {
    md5?: string;
    sha1?: string;
    sha256?: string;
  };
  
  // TLS version extracted from HTTPx (top-level for easy access)
  tls_version?: string;
  
  // Open ports (top-level for easy access)
  open_ports?: number[];
  
  // Nested httpx object (Subfinder format)
  httpx?: {
    httpx_title?: string;
    httpx_webserver?: string;
    httpx_tech?: string[];
    httpx_tls_host?: string;
    httpx_tls_port?: number;
    httpx_tls_subject_cn?: string;
    httpx_tls_subject_an?: string[];
    httpx_tls_issuer_cn?: string;
    httpx_tls_issuer_org?: string[];
    httpx_tls_not_before?: string;
    httpx_tls_not_after?: string;
    httpx_tls_version?: string;
    httpx_tls_cipher?: string;
    httpx_tls_wildcard_certificate?: boolean;
    httpx_tls_fingerprint_hash?: {
      md5?: string;
      sha1?: string;
      sha256?: string;
    };
  };
  
  // Nmap results
  nmap?: {
    target: string;
    open_ports: number[];
  };
  
  // WhatWeb technology detection
  whatweb?: {
    plugins?: Record<string, any>;
  };
  
  // DNSDumpster results
  dnsdumpster?: {
    a_records?: string[];
    mx_records?: string[];
    txt_records?: string[];
    cname_records?: string[];
    ns_records?: string[];
  };
  
  // MXToolbox results
  mxtoolbox?: {
    commandArgument?: string;
    TimeRecorded?: string;
    TimeToComplete?: number;
    ReportingNameServer?: string;
    isEndpoint?: boolean;
    isEmptySubDomain?: boolean;
    Failed?: Array<{
      ID: number;
      Name: string;
      Info: string;
      Url: string | null;
      PublicDescription: string | null;
      IsExcludedByUser: boolean;
    }>;
    Passed?: Array<{
      ID: number;
      Name: string;
      Info?: string;
      Url?: string | null;
      PublicDescription?: string | null;
      IsExcludedByUser?: boolean;
    }>;
    ActualTimeouts?: Array<{
      ID: number;
      Name: string;
      Info: string;
      Url: string | null;
      PublicDescription: string | null;
      IsExcludedByUser: boolean;
    }>;
    Timeouts?: Array<{
      ID: number;
      Name: string;
      Info: string;
      Url: string | null;
      PublicDescription: string | null;
      IsExcludedByUser: boolean;
    }>;
    Warnings?: Array<{
      Name: string;
      Info: string;
      AdditionalInfo?: any[];
    }>;
    Transcript?: Array<{
      TimeStamp?: string;
      Depth?: string;
      ServerName?: string;
      ServerIP?: string;
      Authoritative?: string;
      ElapsedTime?: string;
      Result?: string;
      Question?: string;
      Answers?: string;
    }>;
    Information?: Array<{
      Type: string;
      "Domain Name": string;
      "IP Address": string;
      TTL: string;
      Status: string;
      Time: string;
      "Time (ms)"?: string;
      Auth: string;
      Parent: string;
      Local: string;
      Asn: string;
      IsIPv6: string;
    }>;
    RelatedLookups?: Array<{
      Name: string;
      Url: string;
      Command: string;
      CommandArgument: string;
    }>;
  };
  
  // ZAP security alerts
  zap_alerts?: Array<{
    alert: string;
    risk: string;
    url: string;
    description: string;
    solution: string;
    reference?: string;
  }>;
}
export interface SubdomainKnockpy {
  // Core fields (original Knockpy format)
  name?: string;
  domain: string;
  subdomain?: string;  // ✅ Added for compatibility
  ip?: string[];
  status?: string;
  lastSeen?: string;
  firstSeen?: string;
  
  // Scan metadata
  scan_id?: string;
  scanned_at?: string;
  
  // Common fields (shared with Subfinder)
  technologies?: string[];
  vulnerabilities?: Vulnerability[];
  cves?: any[];
  ports?: Array<{ port: number; protocol?: string; state?: string; service?: string }>;
  open_ports?: number[];
  total_cves?: number;
  
  // HTTPx fields (now populated in Knockpy)
  httpx_status_code?: number;
  httpx_a?: string[];
  httpx_tls_probe_status?: boolean;
  httpx_title?: string;
  httpx_webserver?: string;
  httpx_tech?: string[];
  httpx_ip?: string;
  httpx_cdn?: string[];
  httpx_cname?: string[];
  httpx_content_length?: number;
  
  // HTTPx TLS fields
  httpx_tls_host?: string;
  httpx_tls_port?: number;
  httpx_tls_subject_cn?: string;
  httpx_tls_subject_an?: string[];
  httpx_tls_issuer_cn?: string;
  httpx_tls_issuer_org?: string[];
  httpx_tls_not_before?: string;
  httpx_tls_not_after?: string;
  httpx_tls_version?: string;
  httpx_tls_cipher?: string;
  httpx_tls_wildcard_certificate?: boolean;
  httpx_tls_fingerprint_hash?: {
    md5?: string;
    sha1?: string;
    sha256?: string;
  };
  
  // DNSx fields (now populated in Knockpy)
  dnsx_host?: string;
  dnsx_status_code?: number;
  dnsx_ttl?: number;
  dnsx_resolver?: string[];
  dnsx_a?: string[];
  dnsx_all?: string[];
  dnsx_timestamp?: string;
  dnsx_raw_resp?: any;  // ✅ Structured DNS response (Query ID, Rcode, Opcode)
  
  // Location geolocation
  location?: {
    ip?: string;
    country?: string;
    country_code?: string;
    region?: string;
    city?: string;
    zip?: string;
    latitude?: number;
    longitude?: number;
    timezone?: string;
    isp?: string;
    org?: string;
    as?: string;
  };
  
  // SSL Certificate details
  cert?: [boolean, string?, string?];
  cert_details?: any;
  ssl_certificate?: {
    issuer_cn?: string;
    subject_cn?: string;
    not_after?: string;
    not_before?: string;
  };
  
  // Nmap results
  nmap?: {
    target?: string;
    open_ports?: number[];
  };
  
  // ZAP security scanning
  zap?: any;
  zap_alerts?: any[];
  
  // MXToolbox and DNSDumpster
  mxtoolbox?: any;
  dnsdumpster?: any;
  
  // WhatWeb fingerprinting
  whatweb?: any;
  
  // Legacy fields (backward compatibility)
  http?: [number, string, null];
  https?: [number, string, null];
}

export interface SubdomainSubfinder {
  subdomain: string;
  vulnerabilities?: Vulnerability[];
  ports?: Array<{ port: number; protocol?: string; state?: string; service?: string }>;
  open_ports?: number[];
  technologies?: string[];
  total_cves?: number;
  
  // HTTPx fields
  httpx_status_code?: number;
  httpx_a?: string[];
  httpx_tls_probe_status?: boolean;
  httpx_title?: string;
  httpx_webserver?: string;
  httpx_tech?: string[];
  httpx_tls_host?: string;
  httpx_tls_port?: number;
  httpx_tls_subject_cn?: string;
  httpx_tls_subject_an?: string[];
  httpx_tls_issuer_cn?: string;
  httpx_tls_issuer_org?: string[];
  httpx_tls_not_before?: string;
  httpx_tls_not_after?: string;
  httpx_tls_version?: string;
  httpx_tls_cipher?: string;
  httpx_tls_wildcard_certificate?: boolean;
  httpx_tls_fingerprint_hash?: {
    md5?: string;
    sha1?: string;
    sha256?: string;
  };
  httpx_tls_dns_names?: string[] | null;
  httpx_cname?: string[];
  
  // DNSx fields
  dnsx_host?: string;
  dnsx_status_code?: string | number;
  dnsx_ttl?: number;
  dnsx_resolver?: string[];
  dnsx_a?: string[];
  dnsx_all?: string[];
  dnsx_timestamp?: string;
  dnsx_raw_resp?: {
    a?: string[];
    all?: string[];
    host?: string;
    resolver?: string[];
    status_code?: string;
    timestamp?: string;
    Answer?: Array<{
      Hdr?: {
        Name?: string;
        Rrtype?: number;
        Ttl?: number;
      };
      A?: string;
    }>;
    Rcode?: string;
  };
  
  // Nmap results
  nmap?: {
    target: string;
    open_ports: number[];
  };
  
  // FFUF directory bruteforce
  ffuf?: {
    results: Array<string | { url?: string; path?: string; status?: number; length?: number; words?: number; lines?: number }>;
  };
  ffuf_results?: Array<string | { url?: string; path?: string; status?: number; length?: number; words?: number; lines?: number }>;
  
  // Nuclei vulnerability scanner
  nuclei_matches?: Array<{
    template?: string;
    severity?: string;
    matched_at?: string;
    info?: any;
  }>;
  
  // CVE details from scanner
  cve_details?: Array<{
    cve_id?: string;
    severity?: string;
    description?: string;
  }>;
  
  // Certificate info (legacy format)
  cert?: [boolean, string?, string?];
  ssl_certificate?: {
    subject_cn?: string;
    issuer_cn?: string;
    not_before?: string;
    not_after?: string;
    dns_names?: string[];
    version?: string;
  };

  // Geolocation info
  location?: {
    ip?: string;
    country?: string;
    city?: string;
    latitude?: number;
    longitude?: number;
  };
  
  // ZAP security alerts
  zap_alerts?: Array<{
    alert: string;
    risk: string;
    url: string;
    description: string;
    solution: string;
    reference?: string;
  }>;
  
  // CVE information from Cohere
  cohere_cves?: Array<{
    cve: string;
    severity: string;
    desc: string;
  }>;
  // CVEs extracted from Nuclei or other scanners (simple list of IDs)
  cves?: string[];
  
  // Risk scoring
  risk_score?: number;
  risk_reason?: string;
  risk_suggestions?: string[];
  
  // Risk analysis from HexStrike AI
  risk_analysis?: {
    identified_risks?: string[];
    recommended_fixes?: string[];
    risk_score?: number;
    risk_level?: string;
    summary?: string;
  };
  risk_summary?: string;
  identified_risks?: string[];
  recommended_fixes?: string[];
  risk_analyzed_at?: string;
  
  // NXDOMAIN / info findings
  nxdomain?: boolean;
  findings?: Array<{ name?: string; severity?: string; tool?: string; description?: string }>;
  total_real_vulnerabilities?: number;
  total_findings?: number;
  
  // WAF detection
  waf?: string;
  
  // Response headers from curl
  response_headers?: Record<string, string>;
  
  // CDN detection
  cdn?: boolean;
  
  // HTTPx URL
  httpx_url?: string;
  httpx_content_length?: number;
  
  // Dirsearch results
  dirsearch?: { results?: Array<{ url?: string; status?: number; length?: number; redirect?: string }> };
  
  // Gobuster results
  gobuster?: { results?: Array<{ path?: string; status?: number }> };
  
  // DIG DNS records
  dig?: {
    records?: Record<string, Array<{ name?: string; ttl?: number; class?: string; type?: string; value?: string }>>;
    total_records?: number;
    record_types_found?: string[];
    vulnerabilities?: Array<{ name?: string; severity?: string; description?: string }>;
  };

  // SQLMap SQL injection results
  sqlmap?: {
    target?: string;
    injectable_params?: string[];
    payloads?: string[];
    vulnerabilities?: Array<{ name?: string; severity?: string; description?: string; cves?: string[] }>;
    scan_completed?: boolean;
    skipped?: boolean;
    reason?: string;
    error?: string;
    raw_output?: string;
  };

  // WPScan WordPress scanner results
  wpscan?: {
    target?: string;
    is_wordpress?: boolean;
    wp_version?: string | null;
    plugins?: Record<string, { version?: string; outdated?: boolean; vuln_count?: number }>;
    themes?: Record<string, { version?: string; vuln_count?: number }>;
    users?: string[];
    interesting_findings?: string[];
    vulnerable_plugins?: Array<{ name?: string; version?: string; vuln_count?: number }>;
    vulnerable_themes?: Array<{ name?: string; version?: string; vuln_count?: number }>;
    vulnerabilities?: Array<{ name?: string; severity?: string; description?: string; cves?: string[] }>;
    scan_completed?: boolean;
    skipped?: boolean;
    reason?: string;
    error?: string;
  };

  // GAU (GetAllURLs) archived URL discovery
  gau?: {
    subdomain?: string;
    total_urls?: number;
    urls?: string[];
    interesting_urls?: string[];
    param_urls?: string[];
    js_files?: string[];
    api_endpoints?: string[];
    vulnerabilities?: Array<{ name?: string; severity?: string; description?: string }>;
    error?: string;
  };

  // Waybackurls results
  waybackurls?: {
    subdomain?: string;
    total_urls?: number;
    urls?: string[];
    interesting_urls?: string[];
    param_urls?: string[];
    extensions?: Record<string, number>;
    vulnerabilities?: Array<{ name?: string; severity?: string; description?: string }>;
    error?: string;
  };

  // Amass subdomain enumeration — REMOVED: redundant with subfinder
  // amass?: {
  //   subdomains?: string[];
  //   total?: number;
  //   skipped?: boolean;
  //   reason?: string;
  // };
  
  // WhatWeb fingerprinting
  whatweb?: { plugins?: Record<string, any> };
  
  // Extra scan metadata
  webserver?: string;
  title?: string;
  status_code?: number;
  ip?: string;
  os_guess?: string;
  ttl?: number;
  tool_outputs?: Record<string, string>;
  commands?: string[];
  scan_mode?: string;
  max_level?: number;
  levels_scanned?: number[];
  
  // Command suggestions
  suggested_commands?: string[];
  level_1_commands?: string[];
  explanation?: string;
  
  // Executed commands tree
  executed_commands?: any;
}

export interface Vulnerability {
  name: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  description: string;
  cve?: string;
}

export interface TrendData {
  date: string;
  subdomains: number;
  vulnerabilities: number;
}

// Note: Mock data removed - use real API data instead
// For testing, create test data in your test files, not in type definitions
