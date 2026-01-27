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
  name: string;
  domain: string;
  ip: string[];
  status: string;
  lastSeen: string;
  firstSeen: string;
  technologies: string[];
  vulnerabilities: Vulnerability[];
  http: [number, string, null];
  https: [number, string, null];
  cert: [boolean];
}

export interface SubdomainSubfinder {
  subdomain: string;
  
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
  
  // DNSx fields
  dnsx_host?: string;
  dnsx_status_code?: number;
  dnsx_ttl?: number;
  dnsx_resolver?: string[];
  dnsx_a?: string[];
  dnsx_all?: string[];
  dnsx_timestamp?: string;
  dnsx_raw_resp?: string;
  
  // Nmap results
  nmap?: {
    target: string;
    open_ports: number[];
  };
  
  // FFUF directory bruteforce
  ffuf?: {
    results: string[];
  };
  
  // Certificate info (legacy format)
  cert?: [boolean, string?, string?];
  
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
