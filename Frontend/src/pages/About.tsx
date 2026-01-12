import { Layout } from '../components/layout/Layout';
import { 
  Shield, 
  Search, 
  Zap, 
  Database, 
  TrendingUp, 
  Lock, 
  Globe, 
  Server,
  Terminal,
  FileSearch,
  Bug,
  AlertTriangle,
  CheckCircle2,
  ArrowRight,
  Cpu,
  Network,
  Eye,
  Target,
  Activity,
  Workflow
} from 'lucide-react';

export function About() {
  return (
    <Layout>
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900/20 to-gray-900 py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          {/* Hero Section */}
          <div className="text-center mb-16">
            <div className="inline-flex items-center justify-center p-3 bg-purple-600/20 rounded-full mb-6">
              <Shield className="w-12 h-12 text-purple-400" />
            </div>
            <h1 className="text-5xl font-bold text-white mb-4">
              Advanced Vulnerability Scanner
            </h1>
            <p className="text-xl text-gray-300 max-w-3xl mx-auto">
              A comprehensive automated reconnaissance and security testing platform designed to identify vulnerabilities, 
              map attack surfaces, and provide actionable security insights.
            </p>
          </div>

          {/* Platform Overview */}
          <section className="mb-16">
            <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8">
              <h2 className="text-3xl font-bold text-white mb-6 flex items-center gap-3">
                <Workflow className="w-8 h-8 text-purple-400" />
                Platform Overview
              </h2>
              <p className="text-gray-300 text-lg leading-relaxed mb-6">
                Our Vulnerability Scanner is an enterprise-grade security testing platform that automates the discovery 
                and analysis of security vulnerabilities across your digital infrastructure. Built with modern technologies 
                and powered by AI-driven risk assessment, it provides comprehensive security insights in real-time.
              </p>
              
              <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 mt-8">
                <div className="bg-gradient-to-br from-purple-600/20 to-blue-600/20 p-6 rounded-xl border border-purple-500/30">
                  <Target className="w-10 h-10 text-purple-400 mb-3" />
                  <h3 className="text-white font-bold text-lg mb-2">Automated Discovery</h3>
                  <p className="text-gray-400 text-sm">
                    Automatically discovers subdomains, services, and exposed endpoints across your infrastructure.
                  </p>
                </div>
                
                <div className="bg-gradient-to-br from-blue-600/20 to-cyan-600/20 p-6 rounded-xl border border-blue-500/30">
                  <Activity className="w-10 h-10 text-blue-400 mb-3" />
                  <h3 className="text-white font-bold text-lg mb-2">Real-time Scanning</h3>
                  <p className="text-gray-400 text-sm">
                    Live terminal output and streaming results as scans progress across multiple tools.
                  </p>
                </div>
                
                <div className="bg-gradient-to-br from-cyan-600/20 to-teal-600/20 p-6 rounded-xl border border-cyan-500/30">
                  <Cpu className="w-10 h-10 text-cyan-400 mb-3" />
                  <h3 className="text-white font-bold text-lg mb-2">AI Risk Assessment</h3>
                  <p className="text-gray-400 text-sm">
                    Cohere AI analyzes findings and provides intelligent risk scoring with detailed explanations.
                  </p>
                </div>
                
                <div className="bg-gradient-to-br from-teal-600/20 to-green-600/20 p-6 rounded-xl border border-teal-500/30">
                  <TrendingUp className="w-10 h-10 text-teal-400 mb-3" />
                  <h3 className="text-white font-bold text-lg mb-2">Analytics Dashboard</h3>
                  <p className="text-gray-400 text-sm">
                    Visual analytics, trend analysis, and comprehensive reporting of security posture.
                  </p>
                </div>
              </div>
            </div>
          </section>

          {/* Workflow Flowchart */}
          <section className="mb-16">
            <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8">
              <h2 className="text-3xl font-bold text-white mb-6 flex items-center gap-3">
                <Network className="w-8 h-8 text-blue-400" />
                Complete Scanning Workflow
              </h2>
              
              <div className="space-y-8">
                {/* Flowchart */}
                <div className="relative">
                  {/* Step 1 */}
                  <div className="flex items-center gap-4 mb-6">
                    <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-purple-600 to-purple-700 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg">
                      1
                    </div>
                    <div className="flex-1 bg-gradient-to-r from-purple-600/20 to-purple-600/10 border border-purple-500/30 rounded-xl p-4">
                      <h4 className="text-white font-bold mb-1">Domain Input & Scan Initialization</h4>
                      <p className="text-gray-400 text-sm">User enters target domain → System validates input → Initiates scan session with unique scan_id</p>
                    </div>
                    <ArrowRight className="w-6 h-6 text-gray-600" />
                  </div>

                  {/* Step 2 */}
                  <div className="flex items-center gap-4 mb-6">
                    <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-blue-600 to-blue-700 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg">
                      2
                    </div>
                    <div className="flex-1 bg-gradient-to-r from-blue-600/20 to-blue-600/10 border border-blue-500/30 rounded-xl p-4">
                      <h4 className="text-white font-bold mb-1">Subdomain Discovery (Subfinder)</h4>
                      <p className="text-gray-400 text-sm">Subfinder enumerates all subdomains using OSINT sources → Returns complete subdomain list</p>
                    </div>
                    <ArrowRight className="w-6 h-6 text-gray-600" />
                  </div>

                  {/* Step 3 */}
                  <div className="flex items-center gap-4 mb-6">
                    <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-cyan-600 to-cyan-700 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg">
                      3
                    </div>
                    <div className="flex-1 bg-gradient-to-r from-cyan-600/20 to-cyan-600/10 border border-cyan-500/30 rounded-xl p-4">
                      <h4 className="text-white font-bold mb-1">DNS Resolution (DNSx)</h4>
                      <p className="text-gray-400 text-sm">DNSx resolves discovered subdomains to IP addresses → Filters live hosts → Identifies DNS records</p>
                    </div>
                    <ArrowRight className="w-6 h-6 text-gray-600" />
                  </div>

                  {/* Step 4 */}
                  <div className="flex items-center gap-4 mb-6">
                    <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-teal-600 to-teal-700 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg">
                      4
                    </div>
                    <div className="flex-1 bg-gradient-to-r from-teal-600/20 to-teal-600/10 border border-teal-500/30 rounded-xl p-4">
                      <h4 className="text-white font-bold mb-1">HTTP Probing (HTTPx)</h4>
                      <p className="text-gray-400 text-sm">HTTPx probes live hosts for HTTP/HTTPS services → Extracts titles, status codes, tech stack → Identifies web servers</p>
                    </div>
                    <ArrowRight className="w-6 h-6 text-gray-600" />
                  </div>

                  {/* Step 5 */}
                  <div className="flex items-center gap-4 mb-6">
                    <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-green-600 to-green-700 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg">
                      5
                    </div>
                    <div className="flex-1 bg-gradient-to-r from-green-600/20 to-green-600/10 border border-green-500/30 rounded-xl p-4">
                      <h4 className="text-white font-bold mb-1">Vulnerability Scanning (Nuclei)</h4>
                      <p className="text-gray-400 text-sm">Nuclei runs CVE templates → Detects known vulnerabilities → Reports security issues with severity levels</p>
                    </div>
                    <ArrowRight className="w-6 h-6 text-gray-600" />
                  </div>

                  {/* Step 6 */}
                  <div className="flex items-center gap-4 mb-6">
                    <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-yellow-600 to-yellow-700 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg">
                      6
                    </div>
                    <div className="flex-1 bg-gradient-to-r from-yellow-600/20 to-yellow-600/10 border border-yellow-500/30 rounded-xl p-4">
                      <h4 className="text-white font-bold mb-1">AI Risk Assessment (Cohere)</h4>
                      <p className="text-gray-400 text-sm">Cohere AI analyzes all findings → Generates risk score (1-10) → Provides detailed security explanation</p>
                    </div>
                    <ArrowRight className="w-6 h-6 text-gray-600" />
                  </div>

                  {/* Step 7 */}
                  <div className="flex items-center gap-4 mb-6">
                    <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-orange-600 to-orange-700 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg">
                      7
                    </div>
                    <div className="flex-1 bg-gradient-to-r from-orange-600/20 to-orange-600/10 border border-orange-500/30 rounded-xl p-4">
                      <h4 className="text-white font-bold mb-1">Recursive Tool Execution (3 Levels)</h4>
                      <p className="text-gray-400 text-sm">LLM suggests commands → Executes Nikto, Nmap, testssl, curl, dig → Iterates for 3 levels → Deepens reconnaissance</p>
                    </div>
                    <ArrowRight className="w-6 h-6 text-gray-600" />
                  </div>

                  {/* Step 8 */}
                  <div className="flex items-center gap-4">
                    <div className="flex-shrink-0 w-12 h-12 bg-gradient-to-br from-red-600 to-red-700 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg">
                      8
                    </div>
                    <div className="flex-1 bg-gradient-to-r from-red-600/20 to-red-600/10 border border-red-500/30 rounded-xl p-4">
                      <h4 className="text-white font-bold mb-1">Data Storage & Dashboard Display</h4>
                      <p className="text-gray-400 text-sm">MongoDB stores results → Dashboard renders analytics → User views comprehensive security report with visualizations</p>
                    </div>
                    <CheckCircle2 className="w-6 h-6 text-green-500" />
                  </div>
                </div>

                <div className="bg-gradient-to-r from-purple-600/10 to-blue-600/10 border border-purple-500/20 rounded-xl p-6">
                  <h4 className="text-white font-bold mb-3 flex items-center gap-2">
                    <Zap className="w-5 h-5 text-yellow-400" />
                    Key Features of the Workflow
                  </h4>
                  <ul className="space-y-2 text-gray-300">
                    <li className="flex items-start gap-2">
                      <span className="text-purple-400 mt-1">▸</span>
                      <span><strong>Streaming Output:</strong> Real-time terminal displays progress as each tool executes</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <span className="text-purple-400 mt-1">▸</span>
                      <span><strong>Error Handling:</strong> Automatic retry logic and graceful degradation if tools fail</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <span className="text-purple-400 mt-1">▸</span>
                      <span><strong>Parallel Processing:</strong> Multiple subdomains scanned concurrently for efficiency</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <span className="text-purple-400 mt-1">▸</span>
                      <span><strong>Persistent Storage:</strong> All scan results stored with unique scan_id for historical tracking</span>
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          </section>

          {/* Tools Section */}
          <section className="mb-16">
            <h2 className="text-3xl font-bold text-white mb-8 flex items-center gap-3">
              <Terminal className="w-8 h-8 text-green-400" />
              Security Testing Tools
            </h2>

            <div className="grid lg:grid-cols-2 gap-8">
              {/* Subfinder */}
              <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8 hover:border-purple-500/50 transition-all">
                <div className="flex items-start gap-4 mb-4">
                  <div className="p-3 bg-purple-600/20 rounded-lg">
                    <Search className="w-8 h-8 text-purple-400" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-white mb-2">Subfinder</h3>
                    <span className="text-sm px-3 py-1 bg-purple-600/20 text-purple-400 rounded-full border border-purple-500/30">
                      Subdomain Discovery
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-300 mb-4 leading-relaxed">
                  Fast passive subdomain enumeration tool that discovers valid subdomains using OSINT sources. 
                  Queries multiple databases (VirusTotal, SecurityTrails, Certificate Transparency logs, etc.) 
                  to build a comprehensive subdomain list.
                </p>
                
                <div className="space-y-3">
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Data Sources:</strong> 50+ passive sources including certificate transparency, search engines, DNS datasets
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Speed:</strong> Concurrent queries across all sources for rapid enumeration
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Output:</strong> Clean subdomain list in text format, piped to next tool (DNSx)
                    </span>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-gray-900/50 rounded-lg border border-gray-700">
                  <p className="text-xs text-gray-500 mb-2">Example Command</p>
                  <code className="text-sm text-purple-400 font-mono">subfinder -d example.com -silent</code>
                </div>
              </div>

              {/* DNSx */}
              <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8 hover:border-blue-500/50 transition-all">
                <div className="flex items-start gap-4 mb-4">
                  <div className="p-3 bg-blue-600/20 rounded-lg">
                    <Server className="w-8 h-8 text-blue-400" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-white mb-2">DNSx</h3>
                    <span className="text-sm px-3 py-1 bg-blue-600/20 text-blue-400 rounded-full border border-blue-500/30">
                      DNS Resolution
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-300 mb-4 leading-relaxed">
                  Fast and multi-purpose DNS toolkit that resolves subdomains to IP addresses, validates live hosts, 
                  and extracts DNS records (A, AAAA, CNAME, MX, TXT). Filters out dead domains and enriches subdomain data.
                </p>
                
                <div className="space-y-3">
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">DNS Records:</strong> Extracts A, AAAA, CNAME, NS, MX, TXT records
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Filtering:</strong> Removes non-resolving domains to focus on live targets
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Performance:</strong> Concurrent DNS resolution with custom resolvers
                    </span>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-gray-900/50 rounded-lg border border-gray-700">
                  <p className="text-xs text-gray-500 mb-2">Example Command</p>
                  <code className="text-sm text-blue-400 font-mono">dnsx -l subdomains.txt -resp -json</code>
                </div>
              </div>

              {/* HTTPx */}
              <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8 hover:border-cyan-500/50 transition-all">
                <div className="flex items-start gap-4 mb-4">
                  <div className="p-3 bg-cyan-600/20 rounded-lg">
                    <Globe className="w-8 h-8 text-cyan-400" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-white mb-2">HTTPx</h3>
                    <span className="text-sm px-3 py-1 bg-cyan-600/20 text-cyan-400 rounded-full border border-cyan-500/30">
                      HTTP Probing
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-300 mb-4 leading-relaxed">
                  Fast HTTP toolkit that probes hosts for HTTP/HTTPS services. Extracts titles, status codes, 
                  content lengths, web technologies, and TLS information. Identifies live web applications and their fingerprints.
                </p>
                
                <div className="space-y-3">
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Tech Detection:</strong> Identifies web servers (nginx, Apache), frameworks, CMS platforms
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">TLS Analysis:</strong> Certificate details, issuer, expiration, cipher suites
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">HTTP Info:</strong> Status codes, redirects, titles, content type, server headers
                    </span>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-gray-900/50 rounded-lg border border-gray-700">
                  <p className="text-xs text-gray-500 mb-2">Example Command</p>
                  <code className="text-sm text-cyan-400 font-mono">httpx -l hosts.txt -title -tech-detect -json</code>
                </div>
              </div>

              {/* Nuclei */}
              <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8 hover:border-green-500/50 transition-all">
                <div className="flex items-start gap-4 mb-4">
                  <div className="p-3 bg-green-600/20 rounded-lg">
                    <Bug className="w-8 h-8 text-green-400" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-white mb-2">Nuclei</h3>
                    <span className="text-sm px-3 py-1 bg-green-600/20 text-green-400 rounded-full border border-green-500/30">
                      Vulnerability Scanning
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-300 mb-4 leading-relaxed">
                  Fast and customizable vulnerability scanner based on YAML templates. Tests for CVEs, 
                  misconfigurations, exposed panels, security issues. Uses 5000+ community-maintained templates 
                  to detect known vulnerabilities.
                </p>
                
                <div className="space-y-3">
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">CVE Detection:</strong> Tests for known CVEs across multiple technologies and versions
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Misconfigurations:</strong> Detects exposed panels, default credentials, insecure configs
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Severity Levels:</strong> info, low, medium, high, critical - prioritized findings
                    </span>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-gray-900/50 rounded-lg border border-gray-700">
                  <p className="text-xs text-gray-500 mb-2">Example Command</p>
                  <code className="text-sm text-green-400 font-mono">nuclei -u https://example.com -severity critical,high</code>
                </div>
              </div>

              {/* Nmap */}
              <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8 hover:border-yellow-500/50 transition-all">
                <div className="flex items-start gap-4 mb-4">
                  <div className="p-3 bg-yellow-600/20 rounded-lg">
                    <Network className="w-8 h-8 text-yellow-400" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-white mb-2">Nmap</h3>
                    <span className="text-sm px-3 py-1 bg-yellow-600/20 text-yellow-400 rounded-full border border-yellow-500/30">
                      Port Scanning
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-300 mb-4 leading-relaxed">
                  Network exploration tool and security scanner. Discovers open ports, running services, service versions, 
                  OS detection. Used in recursive scanning to identify exposed services and potential attack vectors.
                </p>
                
                <div className="space-y-3">
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Port Discovery:</strong> Scans common/all ports to identify exposed services
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Service Detection:</strong> -sV flag identifies exact service versions
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Scripts:</strong> NSE scripts for vulnerability detection and enumeration
                    </span>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-gray-900/50 rounded-lg border border-gray-700">
                  <p className="text-xs text-gray-500 mb-2">Example Command</p>
                  <code className="text-sm text-yellow-400 font-mono">nmap -sV -p 80,443 example.com</code>
                </div>
              </div>

              {/* Nikto */}
              <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8 hover:border-orange-500/50 transition-all">
                <div className="flex items-start gap-4 mb-4">
                  <div className="p-3 bg-orange-600/20 rounded-lg">
                    <FileSearch className="w-8 h-8 text-orange-400" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-white mb-2">Nikto</h3>
                    <span className="text-sm px-3 py-1 bg-orange-600/20 text-orange-400 rounded-full border border-orange-500/30">
                      Web Vulnerability Scanner
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-300 mb-4 leading-relaxed">
                  Web server scanner that tests for dangerous files, outdated software versions, 
                  server misconfigurations, and 6700+ potentially dangerous files/CGIs. Comprehensive web application security assessment.
                </p>
                
                <div className="space-y-3">
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">File Detection:</strong> 6700+ checks for dangerous files, admin panels, backup files
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Version Checks:</strong> Identifies outdated server versions with known vulnerabilities
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">SSL Analysis:</strong> Checks for SSL/TLS issues and certificate problems
                    </span>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-gray-900/50 rounded-lg border border-gray-700">
                  <p className="text-xs text-gray-500 mb-2">Example Command</p>
                  <code className="text-sm text-orange-400 font-mono">nikto -h https://example.com</code>
                </div>
              </div>

              {/* testssl.sh */}
              <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8 hover:border-red-500/50 transition-all">
                <div className="flex items-start gap-4 mb-4">
                  <div className="p-3 bg-red-600/20 rounded-lg">
                    <Lock className="w-8 h-8 text-red-400" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-white mb-2">testssl.sh</h3>
                    <span className="text-sm px-3 py-1 bg-red-600/20 text-red-400 rounded-full border border-red-500/30">
                      SSL/TLS Testing
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-300 mb-4 leading-relaxed">
                  Comprehensive SSL/TLS configuration analyzer. Tests for protocol versions, cipher suites, 
                  certificate validity, known vulnerabilities (Heartbleed, POODLE, etc.). Provides detailed TLS security assessment.
                </p>
                
                <div className="space-y-3">
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Protocol Tests:</strong> SSLv2, SSLv3, TLS 1.0/1.1/1.2/1.3 support and vulnerabilities
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Cipher Analysis:</strong> Weak ciphers, forward secrecy, encryption strength
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Certificate:</strong> Validity, chain, revocation status, trust issues
                    </span>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-gray-900/50 rounded-lg border border-gray-700">
                  <p className="text-xs text-gray-500 mb-2">Example Command</p>
                  <code className="text-sm text-red-400 font-mono">testssl.sh https://example.com</code>
                </div>
              </div>

              {/* WhatWeb */}
              <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8 hover:border-pink-500/50 transition-all">
                <div className="flex items-start gap-4 mb-4">
                  <div className="p-3 bg-pink-600/20 rounded-lg">
                    <Eye className="w-8 h-8 text-pink-400" />
                  </div>
                  <div>
                    <h3 className="text-2xl font-bold text-white mb-2">WhatWeb</h3>
                    <span className="text-sm px-3 py-1 bg-pink-600/20 text-pink-400 rounded-full border border-pink-500/30">
                      Web Fingerprinting
                    </span>
                  </div>
                </div>
                
                <p className="text-gray-300 mb-4 leading-relaxed">
                  Web technology identifier that recognizes web technologies including CMS, blogging platforms, 
                  analytics packages, JavaScript libraries, web servers, and embedded devices. 1800+ plugins for identification.
                </p>
                
                <div className="space-y-3">
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Tech Stack:</strong> Identifies CMS (WordPress, Drupal), frameworks (React, Vue)
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Version Info:</strong> Detects specific versions of detected technologies
                    </span>
                  </div>
                  <div className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="w-5 h-5 text-green-400 flex-shrink-0 mt-0.5" />
                    <span className="text-gray-400">
                      <strong className="text-white">Plugins:</strong> 1800+ identification plugins covering vast technology landscape
                    </span>
                  </div>
                </div>

                <div className="mt-6 p-4 bg-gray-900/50 rounded-lg border border-gray-700">
                  <p className="text-xs text-gray-500 mb-2">Example Command</p>
                  <code className="text-sm text-pink-400 font-mono">whatweb https://example.com</code>
                </div>
              </div>
            </div>
          </section>

          {/* How to Access Tools */}
          <section className="mb-16">
            <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8">
              <h2 className="text-3xl font-bold text-white mb-6 flex items-center gap-3">
                <Target className="w-8 h-8 text-red-400" />
                How to Access & Use the Platform
              </h2>

              <div className="space-y-6">
                <div className="bg-gradient-to-r from-purple-600/10 to-blue-600/10 border border-purple-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                    <span className="w-8 h-8 bg-purple-600 rounded-full flex items-center justify-center text-sm">1</span>
                    Main Dashboard (Home)
                  </h3>
                  <p className="text-gray-300 mb-3">
                    The primary scanning interface where you initiate scans:
                  </p>
                  <ul className="space-y-2 text-gray-400 ml-10">
                    <li>• Enter target domain in the search box</li>
                    <li>• Select scan type: <strong className="text-white">Knockpy</strong> (DNS enumeration) or <strong className="text-white">Subfinder</strong> (OSINT subdomain discovery)</li>
                    <li>• Click "Start Scan" to initiate the reconnaissance workflow</li>
                    <li>• Real-time terminal output appears as scan progresses</li>
                    <li>• Results are displayed as cards with subdomain details, risk scores, and findings</li>
                  </ul>
                </div>

                <div className="bg-gradient-to-r from-blue-600/10 to-cyan-600/10 border border-blue-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                    <span className="w-8 h-8 bg-blue-600 rounded-full flex items-center justify-center text-sm">2</span>
                    Analytics Dashboard
                  </h3>
                  <p className="text-gray-300 mb-3">
                    Navigate to <strong className="text-white">Dashboard</strong> link in navbar:
                  </p>
                  <ul className="space-y-2 text-gray-400 ml-10">
                    <li>• View scan statistics: total scans, subdomains discovered, vulnerabilities found</li>
                    <li>• Trend analysis with time-series charts showing scan history</li>
                    <li>• Severity distribution breakdown (critical, high, medium, low)</li>
                    <li>• Filter data by scan type (Knockpy vs Subfinder)</li>
                    <li>• Export reports as PDF for documentation</li>
                  </ul>
                </div>

                <div className="bg-gradient-to-r from-cyan-600/10 to-teal-600/10 border border-cyan-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                    <span className="w-8 h-8 bg-cyan-600 rounded-full flex items-center justify-center text-sm">3</span>
                    Company Assets Management
                  </h3>
                  <p className="text-gray-300 mb-3">
                    Navigate to <strong className="text-white">Assets</strong> link:
                  </p>
                  <ul className="space-y-2 text-gray-400 ml-10">
                    <li>• Register your company domains for organized tracking</li>
                    <li>• Add multiple domains/assets to your inventory</li>
                    <li>• Track security posture across your entire infrastructure</li>
                    <li>• Quick-scan registered assets from centralized view</li>
                  </ul>
                </div>

                <div className="bg-gradient-to-r from-teal-600/10 to-green-600/10 border border-teal-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                    <span className="w-8 h-8 bg-teal-600 rounded-full flex items-center justify-center text-sm">4</span>
                    Real-time Terminal Output
                  </h3>
                  <p className="text-gray-300 mb-3">
                    During active scans, live terminal displays:
                  </p>
                  <ul className="space-y-2 text-gray-400 ml-10">
                    <li>• Tool execution logs (Subfinder → DNSx → HTTPx → Nuclei)</li>
                    <li>• Command outputs from recursive tool execution</li>
                    <li>• LLM-suggested commands and their results</li>
                    <li>• Error messages and debugging information</li>
                    <li>• Progress indicators for each scanning phase</li>
                  </ul>
                </div>

                <div className="bg-gradient-to-r from-green-600/10 to-yellow-600/10 border border-green-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                    <span className="w-8 h-8 bg-green-600 rounded-full flex items-center justify-center text-sm">5</span>
                    Subdomain Details View
                  </h3>
                  <p className="text-gray-300 mb-3">
                    Click any subdomain card to see detailed analysis:
                  </p>
                  <ul className="space-y-2 text-gray-400 ml-10">
                    <li>• <strong className="text-white">Overview:</strong> Domain, IP, ports, HTTP status</li>
                    <li>• <strong className="text-white">Technologies:</strong> Web server, tech stack, CMS</li>
                    <li>• <strong className="text-white">Vulnerabilities:</strong> Nuclei findings with severity levels</li>
                    <li>• <strong className="text-white">AI Risk Assessment:</strong> Cohere-generated risk score and explanation</li>
                    <li>• <strong className="text-white">Recursive Results:</strong> Output from 3 levels of LLM-guided testing</li>
                    <li>• <strong className="text-white">SSL/TLS:</strong> Certificate details, issuer, expiration</li>
                  </ul>
                </div>

                <div className="bg-gradient-to-r from-yellow-600/10 to-orange-600/10 border border-yellow-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
                    <span className="w-8 h-8 bg-yellow-600 rounded-full flex items-center justify-center text-sm">6</span>
                    Profile Settings
                  </h3>
                  <p className="text-gray-300 mb-3">
                    Access your profile via the user menu:
                  </p>
                  <ul className="space-y-2 text-gray-400 ml-10">
                    <li>• View and edit account information</li>
                    <li>• Manage organization details</li>
                    <li>• Update email and contact preferences</li>
                    <li>• Security settings (password change, 2FA - coming soon)</li>
                  </ul>
                </div>
              </div>
            </div>
          </section>

          {/* Technical Architecture */}
          <section className="mb-16">
            <div className="bg-gray-800/50 backdrop-blur-xl border border-gray-700 rounded-2xl p-8">
              <h2 className="text-3xl font-bold text-white mb-6 flex items-center gap-3">
                <Database className="w-8 h-8 text-indigo-400" />
                Technical Architecture
              </h2>

              <div className="grid md:grid-cols-2 gap-6">
                <div className="bg-gradient-to-br from-indigo-600/10 to-purple-600/10 border border-indigo-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4">Frontend Stack</h3>
                  <ul className="space-y-2 text-gray-300">
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-indigo-400 rounded-full"></span>
                      <strong>React 18 + TypeScript:</strong> Type-safe UI components
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-indigo-400 rounded-full"></span>
                      <strong>Vite:</strong> Lightning-fast build tool and dev server
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-indigo-400 rounded-full"></span>
                      <strong>TailwindCSS:</strong> Utility-first styling with dark theme
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-indigo-400 rounded-full"></span>
                      <strong>Recharts:</strong> Data visualization for analytics
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-indigo-400 rounded-full"></span>
                      <strong>React Router:</strong> Client-side routing and navigation
                    </li>
                  </ul>
                </div>

                <div className="bg-gradient-to-br from-purple-600/10 to-pink-600/10 border border-purple-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4">Backend Stack</h3>
                  <ul className="space-y-2 text-gray-300">
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-purple-400 rounded-full"></span>
                      <strong>Flask (Python):</strong> REST API server with JWT auth
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-purple-400 rounded-full"></span>
                      <strong>MongoDB:</strong> NoSQL database for scan results
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-purple-400 rounded-full"></span>
                      <strong>Celery + Redis:</strong> Task queue for async scans
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-purple-400 rounded-full"></span>
                      <strong>Docker:</strong> Containerized deployment
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-purple-400 rounded-full"></span>
                      <strong>SSE:</strong> Server-Sent Events for real-time streaming
                    </li>
                  </ul>
                </div>

                <div className="bg-gradient-to-br from-pink-600/10 to-red-600/10 border border-pink-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4">AI Integration</h3>
                  <ul className="space-y-2 text-gray-300">
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-pink-400 rounded-full"></span>
                      <strong>Cohere API:</strong> Risk assessment and scoring
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-pink-400 rounded-full"></span>
                      <strong>Recursive LLM:</strong> Intelligent command generation
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-pink-400 rounded-full"></span>
                      <strong>Context-aware:</strong> 3-level recursive analysis
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-pink-400 rounded-full"></span>
                      <strong>Natural Language:</strong> Human-readable explanations
                    </li>
                  </ul>
                </div>

                <div className="bg-gradient-to-br from-red-600/10 to-orange-600/10 border border-red-500/30 rounded-xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4">Security Tools</h3>
                  <ul className="space-y-2 text-gray-300">
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-red-400 rounded-full"></span>
                      <strong>ProjectDiscovery:</strong> Subfinder, DNSx, HTTPx, Nuclei
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-red-400 rounded-full"></span>
                      <strong>Nmap:</strong> Network scanning and service detection
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-red-400 rounded-full"></span>
                      <strong>Nikto:</strong> Web server vulnerability scanning
                    </li>
                    <li className="flex items-center gap-2">
                      <span className="w-2 h-2 bg-red-400 rounded-full"></span>
                      <strong>testssl.sh:</strong> SSL/TLS configuration analysis
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          </section>

          {/* Key Features */}
          <section className="mb-16">
            <div className="bg-gradient-to-r from-purple-900/30 to-blue-900/30 border border-purple-500/30 rounded-2xl p-8">
              <h2 className="text-3xl font-bold text-white mb-6 text-center">Why Choose This Platform?</h2>
              
              <div className="grid md:grid-cols-3 gap-6">
                <div className="text-center">
                  <div className="inline-flex p-4 bg-purple-600/20 rounded-full mb-4">
                    <Zap className="w-8 h-8 text-purple-400" />
                  </div>
                  <h3 className="text-white font-bold text-lg mb-2">Automated Workflows</h3>
                  <p className="text-gray-400 text-sm">
                    Set it and forget it - fully automated scanning pipeline handles everything from discovery to analysis
                  </p>
                </div>

                <div className="text-center">
                  <div className="inline-flex p-4 bg-blue-600/20 rounded-full mb-4">
                    <Shield className="w-8 h-8 text-blue-400" />
                  </div>
                  <h3 className="text-white font-bold text-lg mb-2">Comprehensive Coverage</h3>
                  <p className="text-gray-400 text-sm">
                    8+ security tools working together to provide complete attack surface mapping and vulnerability detection
                  </p>
                </div>

                <div className="text-center">
                  <div className="inline-flex p-4 bg-cyan-600/20 rounded-full mb-4">
                    <TrendingUp className="w-8 h-8 text-cyan-400" />
                  </div>
                  <h3 className="text-white font-bold text-lg mb-2">Actionable Insights</h3>
                  <p className="text-gray-400 text-sm">
                    AI-powered risk assessment provides clear, prioritized findings with remediation guidance
                  </p>
                </div>
              </div>
            </div>
          </section>

          {/* Contact/Support */}
          <section>
            <div className="bg-gradient-to-r from-gray-800 to-gray-900 border border-gray-700 rounded-2xl p-8 text-center">
              <h2 className="text-3xl font-bold text-white mb-4">Need Help?</h2>
              <p className="text-gray-300 mb-6 max-w-2xl mx-auto">
                Our platform is designed to be intuitive, but if you need assistance or have questions about specific features, 
                our support team is here to help.
              </p>
              <div className="flex justify-center gap-4">
                {/* <button className="px-6 py-3 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white rounded-lg font-medium transition-all">
                  Contact Support
                </button> */}
                <a
                    href="https://github.com/Omjee73/Vulnerability_Scanner"
                    target="_blank"
                    rel="noopener noreferrer"
                >
                <button className="px-6 py-3 bg-gray-700 hover:bg-gray-600 text-white rounded-lg font-medium transition-colors">
                View Documentation
                </button>
                </a>

              </div>
            </div>
          </section>
        </div>
      </div>
    </Layout>
  );
}
