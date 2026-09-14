import React, { useState, useEffect } from 'react';
import { 
  ShieldAlert, 
  ShieldCheck, 
  AlertTriangle, 
  Network, 
  Activity, 
  Server, 
  Flame, 
  ExternalLink,
  CheckCircle,
  Zap
} from 'lucide-react';
import MetricCard from '../components/MetricCard';
import AttackBreakdownChart from '../components/AttackBreakdownChart';
import TrafficVolumeChart from '../components/TrafficVolumeChart';
import { statsApi, alertsApi, detectionApi } from '../api';

export default function DashboardPage({ onOpenSimulation, setActiveTab }) {
  const [stats, setStats] = useState(null);
  const [recentAlerts, setRecentAlerts] = useState([]);
  const [recentLogs, setRecentLogs] = useState([]);
  const [isLoading, setIsLoading] = useState(true);

  const fetchDashboardData = async () => {
    try {
      const [summaryData, alertsData, logsData] = await Promise.all([
        statsApi.getSummary(),
        alertsApi.getAlerts({ page: 1, page_size: 5, is_resolved: false }),
        detectionApi.getLogs({ page: 1, page_size: 10 }),
      ]);
      setStats(summaryData);
      setRecentAlerts(alertsData.items || []);
      setRecentLogs(logsData.items || []);
    } catch (err) {
      console.error('Failed to load dashboard data:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const handleResolveAlert = async (alertId) => {
    try {
      await alertsApi.updateAlert(alertId, { is_resolved: true });
      setRecentAlerts(prev => prev.filter(a => a.id !== alertId));
    } catch (err) {
      console.error('Failed to resolve alert:', err);
    }
  };

  const traffic = stats?.network_traffic || {};
  const prevStats = stats?.prevention_stats || {};
  const agentStats = stats?.agent_stats || {};
  const breakdown = stats?.attack_breakdown || {};

  return (
    <div className="space-y-6 pb-12">
      {/* Simulation Callout Banner */}
      <div className="p-4 rounded-2xl bg-gradient-to-r from-cyan-950/70 via-slate-900 to-indigo-950/70 border border-cyan-500/30 flex flex-col sm:flex-row items-center justify-between gap-4 shadow-cyber-card">
        <div className="flex items-center space-x-3.5">
          <div className="p-2.5 rounded-xl bg-cyan-950 border border-cyan-500/50 text-cyan-400 shrink-0 shadow-glow-cyan">
            <Zap className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white font-mono uppercase tracking-wide">
              Live Intrusion Detection & Mitigation Engine Active
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Simulate high-volume DoS floods or PortScan reconnaissance sweeps against the ML pipeline.
            </p>
          </div>
        </div>
        <button
          onClick={onOpenSimulation}
          className="px-4 py-2 rounded-lg bg-gradient-to-r from-red-600 to-amber-600 hover:from-red-500 hover:to-amber-500 text-white text-xs font-mono font-bold shadow-glow-red shrink-0 flex items-center space-x-2 transition-all transform hover:scale-105"
        >
          <Flame className="w-4 h-4" />
          <span>Launch Attack Simulator</span>
        </button>
      </div>

      {/* Top Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Total Events Analyzed"
          value={traffic.total_events_analyzed?.toLocaleString() || '0'}
          subtitle={`Benign: ${traffic.benign_events?.toLocaleString() || 0}`}
          icon={Network}
          variant="cyan"
          onClick={() => setActiveTab('logs')}
        />
        <MetricCard
          title="Attacks Detected"
          value={traffic.total_attacks_detected?.toLocaleString() || '0'}
          badge={`${traffic.attack_percentage || 0}% Threat Rate`}
          subtitle="Identified by ML Classifier"
          icon={ShieldAlert}
          variant="red"
          onClick={() => setActiveTab('alerts')}
        />
        <MetricCard
          title="Active Blocked IPs"
          value={prevStats.active_blocked_ips || '0'}
          subtitle="Firewall DROP Rules Enforced"
          icon={ShieldCheck}
          variant="emerald"
          onClick={() => setActiveTab('prevention')}
        />
        <MetricCard
          title="Unresolved Alerts"
          value={prevStats.unresolved_alerts || '0'}
          subtitle={`${prevStats.pending_commands || 0} Mitigation Commands Queued`}
          icon={AlertTriangle}
          variant="amber"
          onClick={() => setActiveTab('alerts')}
        />
      </div>

      {/* Secondary Metrics & Agent Status */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="p-4 rounded-xl bg-cyber-card/80 border border-slate-800/80 shadow-cyber-card flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-lg bg-indigo-950/60 border border-indigo-500/40 text-indigo-400">
              <Server className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-mono text-slate-400 uppercase">Target Agents</span>
              <div className="text-xl font-bold font-mono text-white mt-0.5">
                {agentStats.active_agents || 0} / {agentStats.total_agents || 0} Active
              </div>
            </div>
          </div>
          <button 
            onClick={() => setActiveTab('agents')}
            className="text-xs font-mono text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
          >
            <span>Manage</span>
            <ExternalLink className="w-3 h-3" />
          </button>
        </div>

        <div className="p-4 rounded-xl bg-cyber-card/80 border border-slate-800/80 shadow-cyber-card flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-lg bg-emerald-950/60 border border-emerald-500/40 text-emerald-400">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-mono text-slate-400 uppercase">Executed Rules</span>
              <div className="text-xl font-bold font-mono text-emerald-400 mt-0.5">
                {prevStats.executed_commands || 0} Rules
              </div>
            </div>
          </div>
          <button 
            onClick={() => setActiveTab('prevention')}
            className="text-xs font-mono text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
          >
            <span>View</span>
            <ExternalLink className="w-3 h-3" />
          </button>
        </div>

        <div className="p-4 rounded-xl bg-cyber-card/80 border border-slate-800/80 shadow-cyber-card flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-lg bg-amber-950/60 border border-amber-500/40 text-amber-400">
              <Activity className="w-5 h-5" />
            </div>
            <div>
              <span className="text-xs font-mono text-slate-400 uppercase">Pending Mitigations</span>
              <div className="text-xl font-bold font-mono text-amber-400 mt-0.5">
                {prevStats.pending_commands || 0} Commands
              </div>
            </div>
          </div>
          <button 
            onClick={() => setActiveTab('prevention')}
            className="text-xs font-mono text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
          >
            <span>Audit</span>
            <ExternalLink className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <AttackBreakdownChart 
          breakdown={breakdown} 
          totalAttacks={traffic.total_attacks_detected || 0}
          totalBenign={traffic.benign_events || 0}
        />
        <TrafficVolumeChart recentLogs={recentLogs} />
      </div>

      {/* Recent Incident Alerts Feed */}
      <div className="p-5 rounded-xl bg-cyber-card/90 backdrop-blur-md border border-slate-800/80 shadow-cyber-card space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-slate-800">
          <div className="flex items-center space-x-2.5">
            <div className="p-1.5 rounded-lg bg-red-950/60 text-red-400 border border-red-800/50">
              <AlertTriangle className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wide">
                ACTIVE SECURITY INCIDENT ALERTS
              </h3>
              <p className="text-xs text-slate-400">High-priority intrusions requiring analyst review</p>
            </div>
          </div>
          <button
            onClick={() => setActiveTab('alerts')}
            className="text-xs font-mono text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
          >
            <span>View All Alerts</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </button>
        </div>

        {recentAlerts.length === 0 ? (
          <div className="py-8 text-center text-slate-400 font-mono text-xs">
            <CheckCircle className="w-8 h-8 text-emerald-400 mx-auto mb-2 opacity-80" />
            <span>No unresolved security alerts. All systems operational.</span>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left font-mono text-xs">
              <thead className="text-[11px] text-slate-400 uppercase bg-slate-950/60 border-y border-slate-800">
                <tr>
                  <th className="py-2.5 px-3">ID</th>
                  <th className="py-2.5 px-3">Attack Type</th>
                  <th className="py-2.5 px-3">Source IP</th>
                  <th className="py-2.5 px-3">Severity</th>
                  <th className="py-2.5 px-3">Confidence</th>
                  <th className="py-2.5 px-3">Action</th>
                  <th className="py-2.5 px-3 text-right">Containment</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {recentAlerts.map((alert) => (
                  <tr key={alert.id} className="hover:bg-slate-900/40 transition-colors">
                    <td className="py-3 px-3 text-slate-400 font-semibold">#{alert.id}</td>
                    <td className="py-3 px-3 font-bold text-red-400">{alert.attack_type}</td>
                    <td className="py-3 px-3 text-cyan-300 font-semibold">{alert.source_ip}</td>
                    <td className="py-3 px-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        alert.severity === 'CRITICAL' || alert.severity === 'HIGH'
                          ? 'bg-red-950 text-red-400 border border-red-800'
                          : 'bg-amber-950 text-amber-400 border border-amber-800'
                      }`}>
                        {alert.severity}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-slate-300">
                      {(alert.confidence * 100).toFixed(1)}%
                    </td>
                    <td className="py-3 px-3">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">
                        {alert.action_taken}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-right">
                      <button
                        onClick={() => handleResolveAlert(alert.id)}
                        className="px-2.5 py-1 text-[11px] rounded bg-emerald-950/80 hover:bg-emerald-900 text-emerald-300 border border-emerald-700/50 transition-colors"
                      >
                        Acknowledge
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
