// components/HeroSection.tsx
// export function HeroSection() {
//   return (
    
//     <div className="relative py-20 overflow-hidden">
//       <div className="container mx-auto px-4">
//         <div className="text-center">
//           <h1 className="matrix-text text-4xl md:text-6xl font-bold mb-4">
//             Cystar Subdomain Scanner
//           </h1>
//           <p className="text-primary/80 text-lg md:text-xl max-w-2xl mx-auto">
//             Advanced cybersecurity tool for comprehensive domain analysis and subdomain enumeration
//           </p>
//         </div>
//       </div>
//     </div>
//   );
// }
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Shield, Zap, Globe } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';

export function HeroSection() {
  const { colorPalette } = useTheme();
  const [domain, setDomain] = useState('');
  const navigate = useNavigate();

  const handleScan = (e: React.FormEvent) => {
    e.preventDefault();
    if (domain.trim()) {
      navigate('/scan', { state: { domain: domain.trim() } });
    }
  };

  return (
    <div className="relative py-20 overflow-hidden bg-[var(--color-background)]">
      <div className="container mx-auto px-4">
        <div className="text-center">
          <h1
            className="text-4xl md:text-6xl font-bold mb-4 animate-gradient bg-clip-text text-transparent"
            style={{
              backgroundImage: `linear-gradient(to right, var(--gradient-start), var(--gradient-middle), var(--gradient-end))`,
            }}
          >
            Cystar Subdomain Scanner
          </h1>
          <p
            className="text-lg md:text-xl max-w-2xl mx-auto mb-10"
            style={{ color: 'var(--color-text)', opacity: 0.9 }}
          >
            Advanced cybersecurity tool for comprehensive domain analysis and subdomain enumeration
          </p>

          {/* Scan Input Box */}
          <form onSubmit={handleScan} className="max-w-2xl mx-auto mb-12">
            <div className="relative group">
              <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-purple-500/30 to-blue-500/30 blur-xl opacity-60 group-hover:opacity-100 transition-opacity duration-300" />
              <div className="relative flex items-center bg-white/10 backdrop-blur-md border border-white/20 rounded-xl overflow-hidden group-hover:border-purple-500/50 transition-all duration-300">
                <Search className="w-5 h-5 text-white/50 ml-4 shrink-0" />
                <input
                  type="text"
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  placeholder="Enter domain to scan (e.g., example.com)"
                  className="w-full px-4 py-4 bg-transparent text-white placeholder-white/50 focus:outline-none text-lg"
                />
                <button
                  type="submit"
                  disabled={!domain.trim()}
                  className="shrink-0 px-6 py-4 bg-gradient-to-r from-purple-600 to-blue-600 text-white font-semibold hover:from-purple-700 hover:to-blue-700 transition-all duration-300 disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  Scan Now
                </button>
              </div>
            </div>
          </form>

          {/* Feature Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 max-w-4xl mx-auto">
            <div className="p-6 bg-white/5 backdrop-blur-sm border border-white/10 rounded-xl hover:border-purple-500/30 transition-all duration-300">
              <Globe className="w-8 h-8 text-blue-400 mx-auto mb-3" />
              <h3 className="text-white font-semibold mb-2">Subdomain Discovery</h3>
              <p className="text-white/60 text-sm">Find hidden subdomains with advanced enumeration techniques</p>
            </div>
            <div className="p-6 bg-white/5 backdrop-blur-sm border border-white/10 rounded-xl hover:border-purple-500/30 transition-all duration-300">
              <Shield className="w-8 h-8 text-purple-400 mx-auto mb-3" />
              <h3 className="text-white font-semibold mb-2">Vulnerability Scanning</h3>
              <p className="text-white/60 text-sm">Detect security risks with 150+ scanning tools</p>
            </div>
            <div className="p-6 bg-white/5 backdrop-blur-sm border border-white/10 rounded-xl hover:border-purple-500/30 transition-all duration-300">
              <Zap className="w-8 h-8 text-yellow-400 mx-auto mb-3" />
              <h3 className="text-white font-semibold mb-2">AI Risk Analysis</h3>
              <p className="text-white/60 text-sm">HexStrike AI analyzes and scores risk levels</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

