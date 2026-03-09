// API Configuration
// Centralized API URL configuration using environment variables

export const API_CONFIG = {
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:4000',

  endpoints: {
    // HexStrike scan
    hexstrikeScan: '/api/scans/hexstrike',
    hexstrikeStream: '/api/scans/hexstrike', // append /{id}/stream
    hexstrikeResults: '/api/scans/hexstrike', // append /{id}/results

    // Legacy scan endpoints
    scanSubdomain: '/api/scan_subdomain',
    scanSubdomainSubfinder: '/api/scan_subdomain_subfinder',
    scanFfuf: '/api/scan_ffuf',
    scanNuclei: '/api/scan_nuclei',

    // Data retrieval
    getPorts: '/api/getPorts',
    getPortsSubfinder: '/api/getPorts_subfinder',
    getFfufSubfinder: '/api/getFfuf_subfinder',

    // Statistics
    statistics: '/api/statistics',
    scanTrends: '/scan-trends',

    // Results
    results: '/results',
    resultsSubfinder: '/resultssubfinderchart',

    // Auth
    login: '/auth/login',
    register: '/auth/register',
    logout: '/auth/logout',
    me: '/auth/me',
    profile: '/auth/profile',
    changePassword: '/auth/change-password',
    verifyOtp: '/auth/verify-otp',
    resendOtp: '/auth/resend-otp',
    forgotPassword: '/auth/forgot-password',
    resetPassword: '/auth/reset-password',

    // Assets
    assets: '/api/assets',
  }
};

// Convenience alias used by many components
export const API_BASE_URL = API_CONFIG.baseURL;
