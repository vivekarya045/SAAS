// Mapbox Configuration
// Centralized Mapbox token configuration using environment variables

export const MAPBOX_CONFIG = {
  // Mapbox access token - should be set in .env file
  // Get your token from: https://account.mapbox.com/access-tokens/
  accessToken: import.meta.env.VITE_MAPBOX_TOKEN || 'pk.eyJ1IjoicmFodWwxMjM0amkiLCJhIjoiY20xdXFyOWloMDNxbTJqczdwMGYxbDRqeiJ9.vyf3dcUVhcM8a5R_K5VC-A',
  
  // Default map style
  defaultStyle: 'mapbox://styles/mapbox/streets-v11',
  
  // Default map settings
  defaultZoom: 8,
  
  // Fallback coordinates (London)
  fallbackCoordinates: {
    lat: 51.5074,
    lng: -0.1278
  }
};

// Validate Mapbox token
export const isMapboxConfigured = (): boolean => {
  return MAPBOX_CONFIG.accessToken !== 'your_mapbox_token_here' && 
         MAPBOX_CONFIG.accessToken.length > 0;
};
