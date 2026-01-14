// API Configuration
// Centralized API URL configuration using environment variables

export const API_CONFIG = {
  // Base URL for backend API - defaults to localhost for development
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000',
  
  // API endpoints
  endpoints: {
    // Scan endpoints
    scanSubdomain: '/api/scan_subdomain',
    scanSubdomainSubfinder: '/api/scan_subdomain_subfinder',
    scanFfuf: '/api/scan_ffuf',
    
    // Data retrieval endpoints
    getPorts: '/api/getPorts',
    getPortsSubfinder: '/api/getPorts_subfinder',
    getFfufSubfinder: '/api/getFfuf_subfinder',
    
    // Results endpoints
    results: '/results',
    resultsSubfinder: '/resultssubfinderchart',
    
    // Statistics endpoints
    scanTrends: '/scan-trends',
    
    // Authentication endpoints
    authProfile: '/auth/profile',
    authChangePassword: '/auth/change-password',
    authVerifyOtp: '/auth/verify-otp',
    authMe: '/auth/me',
    
    // Asset endpoints
    assetsGet: '/api/assets',
    assetsSave: '/api/assets'
  }
};

// Helper function to build complete API URL
export const getApiUrl = (endpoint: string): string => {
  return `${API_CONFIG.baseURL}${endpoint}`;
};

// Helper function for scan endpoints
export const getScanUrl = (subdomain: string, endpoint: string): string => {
  return getApiUrl(`${endpoint}?subdomain=${encodeURIComponent(subdomain)}`);
};
