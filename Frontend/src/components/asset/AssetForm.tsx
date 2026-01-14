import { useState, useEffect } from 'react';
import { Plus, Trash2, Globe, Server, Link, Key, X, Eye } from 'lucide-react';
import { Layout } from '../layout/Layout';
import toast from 'react-hot-toast';
import { API_CONFIG } from '../../config/api';

interface Asset {
  _id?: string;
  companyName: string;
  domains: string[];
  ipAddresses: string[];
  endpoints: string[];
  shodanKey?: string;
  fofaKey?: string;
  createdAt?: string;
}

export default function AssetForm() {
  const [formData, setFormData] = useState<Asset>({
    companyName: '',
    domains: [],
    ipAddresses: [],
    endpoints: [],
    shodanKey: '',
    fofaKey: '',
  });

  const [assets, setAssets] = useState<Asset[]>([]);
  const [selectedAsset, setSelectedAsset] = useState<Asset | null>(null);
  const [showModal, setShowModal] = useState(false);

  const [currentInput, setCurrentInput] = useState({
    domain: '',
    ip: '',
    endpoint: '',
  });

  // Fetch assets on component mount
  useEffect(() => {
    fetchAssets();
  }, []);

  const fetchAssets = async () => {
    try {
      console.log('🔄 Fetching assets from:', `${API_CONFIG.baseURL}/api/assets`);

      const response = await fetch(`${API_CONFIG.baseURL}/api/assets`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // ✅ Use cookies for authentication
      });

      console.log('📥 Assets fetch response status:', response.status);
      
      if (!response.ok) {
        const errorData = await response.json();
        console.error('❌ Failed to fetch assets:', errorData);
        
        if (response.status === 401) {
          console.error('❌ 401 Unauthorized when fetching assets');
          toast.error('Session expired. Please login again.');
          setTimeout(() => {
            window.location.href = '/login';
          }, 2000);
          return;
        }
        throw new Error(errorData.error || 'Failed to fetch assets');
      }

      const data = await response.json();
      console.log('✅ Fetched assets:', data);
      console.log('✅ Number of assets:', Array.isArray(data) ? data.length : 0);
      
      // Ensure all assets have array properties initialized and companyName fallback
      const normalizedAssets = Array.isArray(data) ? data.map(asset => ({
        ...asset,
        companyName: asset.companyName || asset.company_name || 'Unknown Company',
        domains: asset.domains || [],
        ipAddresses: asset.ipAddresses || asset.ip_addresses || [],
        endpoints: asset.endpoints || []
      })) : [];
      
      setAssets(normalizedAssets);
    } catch (error) {
      console.error('❌ Error fetching assets:', error);
      // Don't show error toast on component mount to avoid annoying users
    }
  };

  const handleViewAsset = (asset: Asset) => {
    console.log('Viewing asset:', asset);
    setSelectedAsset(asset);
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    setSelectedAsset(null);
  };

  const addItem = (type: 'domain' | 'ip' | 'endpoint') => {
    if (type === 'domain' && currentInput.domain.trim()) {
      if (!currentInput.domain.match(/^[a-zA-Z0-9][a-zA-Z0-9-]{0,61}[a-zA-Z0-9]?(\.[a-zA-Z]{2,})+$/)) {
        toast.error('Please enter a valid domain name');
        return;
      }
      setFormData({
        ...formData,
        domains: [...formData.domains, currentInput.domain.trim()],
      });
      setCurrentInput({ ...currentInput, domain: '' });
    } else if (type === 'ip' && currentInput.ip.trim()) {
      if (!currentInput.ip.match(/^(\d{1,3}\.){3}\d{1,3}$/)) {
        toast.error('Please enter a valid IP address');
        return;
      }
      setFormData({
        ...formData,
        ipAddresses: [...formData.ipAddresses, currentInput.ip.trim()],
      });
      setCurrentInput({ ...currentInput, ip: '' });
    } else if (type === 'endpoint' && currentInput.endpoint.trim()) {
      if (!currentInput.endpoint.match(/^https?:\/\/.+/)) {
        toast.error('Please enter a valid URL starting with http:// or https://');
        return;
      }
      setFormData({
        ...formData,
        endpoints: [...formData.endpoints, currentInput.endpoint.trim()],
      });
      setCurrentInput({ ...currentInput, endpoint: '' });
    }
  };

  const removeItem = (type: 'domain' | 'ip' | 'endpoint', index: number) => {
    if (type === 'domain') {
      setFormData({
        ...formData,
        domains: formData.domains.filter((_, i) => i !== index),
      });
    } else if (type === 'ip') {
      setFormData({
        ...formData,
        ipAddresses: formData.ipAddresses.filter((_, i) => i !== index),
      });
    } else if (type === 'endpoint') {
      setFormData({
        ...formData,
        endpoints: formData.endpoints.filter((_, i) => i !== index),
      });
    }
  };

  const deleteAsset = async (assetId: string) => {
    try {
      console.log('Deleting asset:', assetId);

      const response = await fetch(`${API_CONFIG.baseURL}/api/assets/${assetId}`, {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // ✅ Use cookies for authentication
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to delete asset');
      }

      toast.success('Asset deleted successfully');
      fetchAssets();
    } catch (error) {
      console.error('Error deleting asset:', error);
      toast.error('Failed to delete asset');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    console.log('=== Asset Save Started ===');
    console.log('Form data:', formData);

    if (!formData.companyName.trim()) {
      toast.error('Company name is required');
      return;
    }

    if (formData.domains.length === 0 && formData.ipAddresses.length === 0 && 
        formData.endpoints.length === 0) {
      toast.error('Please add at least one asset (domain, IP, or endpoint)');
      return;
    }

    try {
      const apiUrl = `${API_CONFIG.baseURL}/api/assets`;
      console.log('📤 Sending POST request to:', apiUrl);

      const response = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        credentials: 'include', // ✅ Use cookies for authentication
        body: JSON.stringify(formData),
      });

      console.log('📥 Response status:', response.status);
      
      const data = await response.json();
      console.log('Response data:', data);

      if (!response.ok) {
        if (response.status === 401) {
          console.error('❌ 401 Unauthorized - Session expired');
          toast.error('Session expired. Please login again.');
          setTimeout(() => {
            window.location.href = '/login';
          }, 2000);
          return;
        }
        throw new Error(data.error || `Server error: ${response.status}`);
      }

      console.log('✅ Assets saved successfully');
      toast.success('Assets saved successfully!');
      
      // Reset form
      setFormData({
        companyName: '',
        domains: [],
        ipAddresses: [],
        endpoints: [],
        shodanKey: '',
        fofaKey: '',
      });

      // Refresh assets list
      fetchAssets();
    } catch (error: any) {
      console.error('❌ Error saving assets:', error);
      console.error('Error details:', {
        message: error.message,
        name: error.name,
        stack: error.stack
      });
      toast.error(error.message || 'Failed to save assets. Please try again.');
    }
  };

  return (
    <Layout>
      <div className="flex min-h-screen bg-[#1a1f3a]">
        {/* Sidebar with saved assets */}
        <div className="w-80 bg-[#252b48] border-r border-blue-900/30 p-6 overflow-y-auto">
          <h2 className="text-xl font-semibold mb-4 text-blue-100">Saved Assets</h2>
          {assets.length === 0 ? (
            <p className="text-blue-300/60 text-sm">No assets saved yet</p>
          ) : (
            <div className="space-y-3">
              {assets.map((asset) => (
                <div
                  key={asset._id}
                  className="p-4 bg-[#2d3454] rounded-lg border border-blue-900/40 hover:border-blue-500/60 hover:shadow-lg hover:shadow-blue-500/20 transition-all cursor-pointer"
                  onClick={() => handleViewAsset(asset)}
                >
                  <div className="flex justify-between items-start mb-2">
                    <h3 className="font-medium text-blue-50 flex-1">{asset.companyName || 'Unknown Company'}</h3>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        if (asset._id) deleteAsset(asset._id);
                      }}
                      className="text-red-500 hover:text-red-700 p-1"
                      title="Delete"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                  <div className="text-xs text-blue-300/80 space-y-1">
                    {(asset.domains && asset.domains.length > 0) && (
                      <div className="flex items-center gap-1">
                        <Globe className="w-3 h-3" />
                        <span>{asset.domains.length} domains</span>
                      </div>
                    )}
                    {(asset.ipAddresses && asset.ipAddresses.length > 0) && (
                      <div className="flex items-center gap-1">
                        <Server className="w-3 h-3" />
                        <span>{asset.ipAddresses.length} IPs</span>
                      </div>
                    )}
                    {(asset.endpoints && asset.endpoints.length > 0) && (
                      <div className="flex items-center gap-1">
                        <Link className="w-3 h-3" />
                        <span>{asset.endpoints.length} endpoints</span>
                      </div>
                    )}
                    {(asset.shodanKey || asset.fofaKey) && (
                      <div className="flex items-center gap-1">
                        <Key className="w-3 h-3" />
                        <span>API keys configured</span>
                      </div>
                    )}
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleViewAsset(asset);
                    }}
                    className="mt-2 text-blue-400 hover:text-blue-300 text-xs flex items-center gap-1"
                  >
                    <Eye className="w-3 h-3" />
                    View Details
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Main Form */}
        <div className="flex-1 p-8">
          <div className="max-w-4xl mx-auto">
            <h1 className="text-3xl font-bold text-blue-50 mb-8">Asset Management</h1>

            <form onSubmit={handleSubmit} className="space-y-8 bg-[#252b48] p-8 rounded-xl shadow-2xl border border-blue-900/30">
              {/* Company Name */}
              <div>
                <label className="block text-sm font-medium text-blue-200 mb-2">
                  Company Name *
                </label>
                <input
                  type="text"
                  value={formData.companyName}
                  onChange={(e) => setFormData({ ...formData, companyName: e.target.value })}
                  className="w-full px-4 py-2 bg-[#1a1f3a] border border-blue-900/50 text-blue-50 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 placeholder-blue-400/40"
                  placeholder="Enter company name"
                  required
                />
              </div>

              {/* Domains */}
              <div>
                <label className="block text-sm font-medium text-blue-200 mb-2">
                  <Globe className="inline w-4 h-4 mr-2" />
                  Domains <span className="text-blue-400/60 text-xs">(Optional)</span>
                </label>
                <div className="flex gap-2 mb-3">
                  <input
                    type="text"
                    value={currentInput.domain}
                    onChange={(e) =>
                      setCurrentInput({ ...currentInput, domain: e.target.value })
                    }
                    onKeyPress={(e) => e.key === 'Enter' && (e.preventDefault(), addItem('domain'))}
                    className="flex-1 px-4 py-2 bg-[#1a1f3a] border border-blue-900/50 text-blue-50 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 placeholder-blue-400/40"
                    placeholder="example.com"
                  />
                  <button
                    type="button"
                    onClick={() => addItem('domain')}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
                  >
                    <Plus className="w-5 h-5" />
                  </button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {formData.domains.map((domain, index) => (
                    <div
                      key={index}
                      className="flex items-center gap-2 bg-blue-50 px-3 py-1 rounded-full"
                    >
                      <span className="text-sm text-blue-700">{domain}</span>
                      <button
                        type="button"
                        onClick={() => removeItem('domain', index)}
                        className="text-blue-700 hover:text-red-600"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              {/* IP Addresses */}
              <div>
                <label className="block text-sm font-medium text-blue-200 mb-2">
                  <Server className="inline w-4 h-4 mr-2" />
                  IP Addresses <span className="text-blue-400/60 text-xs">(Optional)</span>
                </label>
                <div className="flex gap-2 mb-3">
                  <input
                    type="text"
                    value={currentInput.ip}
                    onChange={(e) =>
                      setCurrentInput({ ...currentInput, ip: e.target.value })
                    }
                    onKeyPress={(e) => e.key === 'Enter' && (e.preventDefault(), addItem('ip'))}
                    className="flex-1 px-4 py-2 bg-[#1a1f3a] border border-blue-900/50 text-blue-50 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 placeholder-blue-400/40"
                    placeholder="192.168.1.1"
                  />
                  <button
                    type="button"
                    onClick={() => addItem('ip')}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
                  >
                    <Plus className="w-5 h-5" />
                  </button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {formData.ipAddresses.map((ip, index) => (
                    <div
                      key={index}
                      className="flex items-center gap-2 bg-green-50 px-3 py-1 rounded-full"
                    >
                      <span className="text-sm text-green-700">{ip}</span>
                      <button
                        type="button"
                        onClick={() => removeItem('ip', index)}
                        className="text-green-700 hover:text-red-600"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              {/* Endpoints */}
              <div>
                <label className="block text-sm font-medium text-blue-200 mb-2">
                  <Link className="inline w-4 h-4 mr-2" />
                  Endpoints <span className="text-blue-400/60 text-xs">(Optional)</span>
                </label>
                <div className="flex gap-2 mb-3">
                  <input
                    type="text"
                    value={currentInput.endpoint}
                    onChange={(e) =>
                      setCurrentInput({ ...currentInput, endpoint: e.target.value })
                    }
                    onKeyPress={(e) => e.key === 'Enter' && (e.preventDefault(), addItem('endpoint'))}
                    className="flex-1 px-4 py-2 bg-[#1a1f3a] border border-blue-900/50 text-blue-50 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 placeholder-blue-400/40"
                    placeholder="https://api.example.com"
                  />
                  <button
                    type="button"
                    onClick={() => addItem('endpoint')}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
                  >
                    <Plus className="w-5 h-5" />
                  </button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {formData.endpoints.map((endpoint, index) => (
                    <div
                      key={index}
                      className="flex items-center gap-2 bg-purple-50 px-3 py-1 rounded-full"
                    >
                      <span className="text-sm text-purple-700">{endpoint}</span>
                      <button
                        type="button"
                        onClick={() => removeItem('endpoint', index)}
                        className="text-purple-700 hover:text-red-600"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              {/* API Keys Section */}
              <div className="space-y-6">
                <h3 className="text-lg font-semibold text-blue-100 flex items-center gap-2">
                  <Key className="w-5 h-5" />
                  API Keys <span className="text-blue-400/60 text-sm font-normal">(Optional - for enhanced scanning)</span>
                </h3>
                
                {/* Shodan API Key */}
                <div>
                  <label className="block text-sm font-medium text-blue-200 mb-2">
                    Shodan API Key
                    <span className="text-blue-400/60 text-xs ml-2">(Optional)</span>
                  </label>
                  <input
                    type="text"
                    value={formData.shodanKey || ''}
                    onChange={(e) => setFormData({ ...formData, shodanKey: e.target.value })}
                    className="w-full px-4 py-2 bg-[#1a1f3a] border border-blue-900/50 text-blue-50 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 placeholder-blue-400/40"
                    placeholder="Enter your Shodan API key for port scanning"
                  />
                  <p className="text-xs text-blue-400/50 mt-1">Get your key from <a href="https://account.shodan.io/" target="_blank" rel="noopener noreferrer" className="underline hover:text-blue-300">shodan.io</a></p>
                </div>

                {/* FOFA API Key */}
                <div>
                  <label className="block text-sm font-medium text-blue-200 mb-2">
                    FOFA API Key
                    <span className="text-blue-400/60 text-xs ml-2">(Optional)</span>
                  </label>
                  <input
                    type="text"
                    value={formData.fofaKey || ''}
                    onChange={(e) => setFormData({ ...formData, fofaKey: e.target.value })}
                    className="w-full px-4 py-2 bg-[#1a1f3a] border border-blue-900/50 text-blue-50 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 placeholder-blue-400/40"
                    placeholder="Enter your FOFA API key for asset discovery"
                  />
                  <p className="text-xs text-blue-400/50 mt-1">Get your key from <a href="https://fofa.info/" target="_blank" rel="noopener noreferrer" className="underline hover:text-blue-300">fofa.info</a></p>
                </div>
              </div>

              <button
                type="submit"
                className="w-full bg-blue-600 text-white py-3 rounded-lg font-semibold hover:bg-blue-700 transition shadow-lg"
              >
                Save Assets
              </button>
            </form>
          </div>
        </div>
      </div>

      {/* Modal for viewing asset details */}
      {showModal && selectedAsset && (
        <div className="fixed inset-0 bg-black bg-opacity-70 flex items-center justify-center z-50 p-4">
          <div className="bg-[#252b48] rounded-lg max-w-3xl w-full max-h-[90vh] overflow-y-auto border border-blue-900/50 shadow-2xl">
            <div className="sticky top-0 bg-[#2d3454] border-b border-blue-900/50 p-6 flex justify-between items-center">
              <h2 className="text-2xl font-bold text-blue-50">{selectedAsset.companyName || 'Unknown Company'}</h2>
              <button
                onClick={closeModal}
                className="text-blue-300 hover:text-blue-100 p-2 rounded-full hover:bg-blue-900/30"
              >
                <X className="w-6 h-6" />
              </button>
            </div>
            
            <div className="p-6 space-y-6">
              {/* Domains */}
              {(selectedAsset.domains && selectedAsset.domains.length > 0) && (
                <div>
                  <h3 className="text-lg font-semibold text-blue-100 mb-3 flex items-center gap-2">
                    <Globe className="w-5 h-5 text-blue-400" />
                    Domains ({selectedAsset.domains.length})
                  </h3>
                  <div className="bg-[#1a1f3a] rounded-lg p-4 border border-blue-900/40">
                    <ul className="space-y-2">
                      {selectedAsset.domains.map((domain, index) => (
                        <li key={index} className="text-blue-300 font-mono text-sm">
                          • {domain}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              {/* IP Addresses */}
              {(selectedAsset.ipAddresses && selectedAsset.ipAddresses.length > 0) && (
                <div>
                  <h3 className="text-lg font-semibold text-blue-100 mb-3 flex items-center gap-2">
                    <Server className="w-5 h-5 text-green-400" />
                    IP Addresses ({selectedAsset.ipAddresses.length})
                  </h3>
                  <div className="bg-[#1a1f3a] rounded-lg p-4 border border-green-900/40">
                    <ul className="space-y-2">
                      {selectedAsset.ipAddresses.map((ip, index) => (
                        <li key={index} className="text-green-300 font-mono text-sm">
                          • {ip}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              {/* Endpoints */}
              {(selectedAsset.endpoints && selectedAsset.endpoints.length > 0) && (
                <div>
                  <h3 className="text-lg font-semibold text-blue-100 mb-3 flex items-center gap-2">
                    <Link className="w-5 h-5 text-purple-400" />
                    Endpoints ({selectedAsset.endpoints.length})
                  </h3>
                  <div className="bg-[#1a1f3a] rounded-lg p-4 border border-purple-900/40">
                    <ul className="space-y-2">
                      {selectedAsset.endpoints.map((endpoint, index) => (
                        <li key={index} className="text-purple-300 font-mono text-sm break-all">
                          • {endpoint}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              {/* API Keys */}
              {(selectedAsset.shodanKey || selectedAsset.fofaKey) && (
                <div>
                  <h3 className="text-lg font-semibold text-blue-100 mb-3 flex items-center gap-2">
                    <Key className="w-5 h-5 text-yellow-400" />
                    API Keys Configured
                  </h3>
                  <div className="bg-[#1a1f3a] rounded-lg p-4 border border-yellow-900/40 space-y-3">
                    {selectedAsset.shodanKey && (
                      <div className="border-b border-yellow-900/30 pb-2">
                        <div className="font-semibold text-yellow-300 text-sm mb-1">
                          Shodan API Key
                        </div>
                        <div className="text-yellow-400/80 font-mono text-xs break-all">
                          {selectedAsset.shodanKey}
                        </div>
                      </div>
                    )}
                    {selectedAsset.fofaKey && (
                      <div>
                        <div className="font-semibold text-yellow-300 text-sm mb-1">
                          FOFA API Key
                        </div>
                        <div className="text-yellow-400/80 font-mono text-xs break-all">
                          {selectedAsset.fofaKey}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {selectedAsset.createdAt && (
                <div className="text-xs text-blue-400/60 pt-4 border-t border-blue-900/30">
                  Created: {new Date(selectedAsset.createdAt).toLocaleString()}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
