import React, { useEffect, useState } from "react";
import {
  BarChart as BarIcon,
  ShieldCheck,
  Users,
  Timer,
  AlertTriangle,
  Clock,
  Shield,
  XCircle,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "../ui/card";
import { Badge } from "../ui/badge";
import { API_BASE_URL } from "../../config/api";

// ===== Types =====
interface StatisticsData {
  stats: {
    total_scans: number;
    total_subdomains: number;
    total_vulnerabilities: number;
  };
  scan_trends: Array<{ date: string; scans: number }>;
  severity_distribution: {
    critical: number;
    high: number;
    medium: number;
    low: number;
    info?: number;
  };
  alerts: Array<{
    subdomain: string;
    severity: string;
    message: string;
    details: string;
    tool?: string;
  }>;
  scan_mode?: string;
}

// ===== Main Component =====
export default function Dashboard() {
  const [stats, setStats] = useState<StatisticsData | null>(null);
  const [loading, setLoading] = useState(true);

  // Fetch HexStrike statistics from backend
  useEffect(() => {
    const fetchStatistics = async () => {
      try {
        setLoading(true);
        const response = await fetch(`${API_BASE_URL}/api/statistics`, {
          credentials: 'include'
        });
        
        if (response.ok) {
          const data = await response.json();
          setStats(data);
        } else {
          console.error('Failed to fetch HexStrike statistics:', response.statusText);
        }
      } catch (error) {
        console.error('Error fetching HexStrike statistics:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchStatistics();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-black via-slate-900 to-purple-950 text-white pb-20">
        <div className="pt-8 px-6 flex justify-center items-center">
          <div className="text-xl">Loading statistics...</div>
        </div>
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-black via-slate-900 to-purple-950 text-white pb-20">
        <div className="pt-8 px-6">
          <div className="text-xl text-red-400">Failed to load statistics</div>
        </div>
      </div>
    );
  }

  // Prepare chart data
  const categoryDistribution = [
    { 
      name: 'Vulnerabilities', 
      critical: stats.severity_distribution.critical,
      high: stats.severity_distribution.high,
      medium: stats.severity_distribution.medium,
      low: stats.severity_distribution.low
    }
  ];

  const displayStats = [
    { name: "Total Scans", value: stats.stats.total_scans, icon: <BarIcon className="w-5 h-5" /> },
    { name: "Subdomains Found", value: stats.stats.total_subdomains, icon: <ShieldCheck className="w-5 h-5" /> },
    { name: "Vulnerabilities Found", value: stats.stats.total_vulnerabilities, icon: <AlertTriangle className="w-5 h-5" /> },
  ];

  const criticalCount = stats.alerts.filter(a => a.severity === 'critical').length;
  const highCount = stats.alerts.filter(a => a.severity === 'high').length;

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'bg-red-500/20 text-red-400 border-red-500';
      case 'high': return 'bg-orange-500/20 text-orange-400 border-orange-500';
      case 'medium': return 'bg-yellow-500/20 text-yellow-400 border-yellow-500';
      default: return 'bg-blue-500/20 text-blue-400 border-blue-500';
    }
  };

  const getTypeIcon = (severity: string) => {
    switch (severity) {
      case 'critical':
        return <XCircle className="h-4 w-4" />;
      case 'high':
        return <AlertTriangle className="h-4 w-4" />;
      default:
        return <Shield className="h-4 w-4" />;
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-black via-slate-900 to-purple-950 text-white pb-20">
      <div className="pt-8 px-6">
        <div className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-4xl font-bold mb-2">HexStrike Security Dashboard</h1>
            <p className="text-gray-400">Live insights from your AI-powered HexStrike scans.</p>
          </div>
        </div>

        {/* Stat Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 mb-10">
          {displayStats.map((stat) => (
            <div
              key={stat.name}
              className="bg-gradient-to-r from-purple-700 to-purple-900 border border-purple-600 rounded-xl p-5 shadow-md hover:shadow-purple-500/30 transition-all"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-gray-300">{stat.name}</p>
                  <p className="text-2xl font-bold mt-1">{stat.value}</p>
                </div>
                <div className="bg-white/10 p-2 rounded-full">{stat.icon}</div>
              </div>
            </div>
          ))}
        </div>

        {/* Charts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          {/* Scan Trends */}
          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <CardTitle className="text-white">📈 Recent Scan Activity</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="w-full h-[300px]">
                {stats.scan_trends && stats.scan_trends.length > 0 ? (
                  <ResponsiveContainer>
                    <LineChart data={stats.scan_trends}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis dataKey="date" stroke="#9CA3AF" />
                      <YAxis stroke="#9CA3AF" />
                      <Tooltip />
                      <Line type="monotone" dataKey="scans" stroke="#60A5FA" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex items-center justify-center h-full text-gray-400">
                    No scan data available yet
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Vulnerability Categories */}
          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <CardTitle className="text-white">🧪 Vulnerability Distribution</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="w-full h-[300px]">
                {stats.stats.total_vulnerabilities > 0 ? (
                  <ResponsiveContainer>
                    <BarChart data={categoryDistribution}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis dataKey="name" stroke="#9CA3AF" />
                      <YAxis stroke="#9CA3AF" />
                      <Tooltip />
                      <Bar dataKey="critical" stackId="a" fill="#DC2626" />
                      <Bar dataKey="high" stackId="a" fill="#EA580C" />
                      <Bar dataKey="medium" stackId="a" fill="#EAB308" />
                      <Bar dataKey="low" stackId="a" fill="#22C55E" />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex items-center justify-center h-full text-gray-400">
                    No vulnerabilities found yet
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Critical Alerts Overview */}
        <div className="space-y-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-red-900/30 border border-red-500/50 rounded-lg p-4">
              <div className="text-2xl font-bold text-red-400">{criticalCount}</div>
              <div className="text-sm text-red-300">Critical Issues</div>
            </div>
            <div className="bg-orange-900/30 border border-orange-500/50 rounded-lg p-4">
              <div className="text-2xl font-bold text-orange-400">{highCount}</div>
              <div className="text-sm text-orange-300">High Priority</div>
            </div>
            <div className="bg-yellow-900/30 border border-yellow-500/50 rounded-lg p-4">
              <div className="text-2xl font-bold text-yellow-400">{stats.severity_distribution.medium}</div>
              <div className="text-sm text-yellow-300">Medium Severity</div>
            </div>
            <div className="bg-green-900/30 border border-green-500/50 rounded-lg p-4">
              <div className="text-2xl font-bold text-green-400">{stats.severity_distribution.low}</div>
              <div className="text-sm text-green-300">Low Severity</div>
            </div>
          </div>

          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-red-400" />
                Critical Security Issues Requiring Immediate Attention
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {stats.alerts && stats.alerts.length > 0 ? (
                stats.alerts
                  .sort((a, b) => {
                    const order: Record<string, number> = { critical: 0, high: 1, medium: 2, low: 3 };
                    return order[a.severity] - order[b.severity];
                  })
                  .slice(0, 10)
                  .map((alert, idx) => (
                    <div key={idx} className="bg-slate-700/50 rounded-lg p-4 border-l-4 border-red-500">
                      <div className="flex items-start gap-3">
                        <div className="text-red-400 mt-1">
                          {getTypeIcon(alert.severity)}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <span className="font-medium text-white">{alert.subdomain}</span>
                            <Badge className={getSeverityColor(alert.severity)}>
                              {alert.severity.toUpperCase()}
                            </Badge>
                            {alert.tool && (
                              <span className="text-xs text-gray-400">via {alert.tool}</span>
                            )}
                          </div>
                          <div className="text-sm text-slate-300 mb-2">{alert.message}</div>
                          <div className="text-xs text-slate-400">{alert.details}</div>
                        </div>
                      </div>
                    </div>
                  ))
              ) : (
                <div className="text-center py-8 text-gray-400">
                  No critical or high severity issues found. Your scans look good! 🎉
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
