import React, { useState, useEffect } from 'react';
import { 
  ShieldCheck, 
  ShieldAlert, 
  Terminal, 
  Plus, 
  RefreshCw, 
  Trash2, 
  CheckCircle, 
  Clock, 
  AlertOctagon,
  Code
} from 'lucide-react';
import { preventionApi } from '../api';
import BlockIPModal from '../components/BlockIPModal';

export default function PreventionPage() {
  const [subTab, setSubTab] = useState('blocked'); // 'blocked' | 'commands'
  const [blockedIps, setBlockedIps] = useState([]);
  const [commands, setCommands] = useState([]);
  const [isBlockModalOpen, setIsBlockModalOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [statusFilter, setStatusFilter] = useState('');

  const fetchBlocked = async () => {
    setIsLoading(true);
    try {
      const data = await preventionApi.getBlockedIPs({ page: 1, page_size: 50 });
      setBlockedIps(data.items || []);
    } catch (err) {
      console.error('Failed to load blocked IPs:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const fetchCommands = async () => {
    setIsLoading(true);
    try {
      const params = { page: 1, page_size: 50 };
      if (statusFilter) params.status = statusFilter;
      const data = await preventionApi.getCommands(params);
      setCommands(data.items || []);
    } catch (err) {
      console.error('Failed to load prevention commands:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (subTab === 'blocked') {
      fetchBlocked();
    } else {
      fetchCommands();
    }
  }, [subTab, statusFilter]);

  const handleUnblock = async (ip) => {
    if (!window.confirm(`Are you sure you want to unblock ${ip}?`)) return;
    try {
      await preventionApi.unblockIP({
        ip_address: ip,
        reason: 'Manual unblock from SOC Dashboard'
      });
      fetchBlocked();
    } catch (err) {
      console.error('Failed to unblock IP:', err);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <ShieldCheck className="w-6 h-6 text-emerald-400" />
            <span>Firewall Mitigation & Containment</span>
          </h1>
          <p className="text-xs text-slate-400 font-mono mt-1">
            Automated Linux iptables enforcement rules and target server dispatch queue
          </p>
        </div>

        <div className="flex items-center space-x-2 self-start sm:self-auto">
          <button
            onClick={() => subTab === 'blocked' ? fetchBlocked() : fetchCommands()}
            className="p-2 rounded-lg bg-slate-900 border border-slate-700 text-slate-300 hover:text-cyan-400 flex items-center space-x-1.5 text-xs font-mono"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          <button
            onClick={() => setIsBlockModalOpen(true)}
            className="px-3 py-2 rounded-lg bg-red-600 hover:bg-red-500 text-white font-mono text-xs font-bold shadow-glow-red flex items-center space-x-1.5"
          >
            <Plus className="w-4 h-4" />
            <span>Block IP Address</span>
          </button>
        </div>
      </div>

      {/* Sub Tabs */}
      <div className="flex border-b border-slate-800 font-mono text-xs">
        <button
          onClick={() => setSubTab('blocked')}
          className={`px-4 py-2.5 border-b-2 font-bold transition-all flex items-center space-x-2 ${
            subTab === 'blocked'
              ? 'border-cyan-400 text-cyan-300 bg-cyan-950/20'
              : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          <ShieldAlert className="w-4 h-4" />
          <span>Active Blocklist ({blockedIps.filter(b => b.is_active).length})</span>
        </button>
        <button
          onClick={() => setSubTab('commands')}
          className={`px-4 py-2.5 border-b-2 font-bold transition-all flex items-center space-x-2 ${
            subTab === 'commands'
              ? 'border-cyan-400 text-cyan-300 bg-cyan-950/20'
              : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          <Terminal className="w-4 h-4" />
          <span>Dispatched Agent Commands</span>
        </button>
      </div>

      {subTab === 'blocked' ? (
        /* Blocked IPs Table */
        <div className="rounded-xl bg-cyber-card/90 border border-slate-800 shadow-cyber-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left font-mono text-xs">
              <thead className="text-[11px] text-slate-400 uppercase bg-slate-950/80 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Blocked IP</th>
                  <th className="py-3 px-4">Reason / Threat</th>
                  <th className="py-3 px-4">Attack Type</th>
                  <th className="py-3 px-4">Blocked At</th>
                  <th className="py-3 px-4">Expires At</th>
                  <th className="py-3 px-4">Auto-Blocked</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {blockedIps.length === 0 ? (
                  <tr>
                    <td colSpan="8" className="py-8 text-center text-slate-400">
                      No blocked IP records in database.
                    </td>
                  </tr>
                ) : (
                  blockedIps.map((record) => (
                    <tr key={record.id} className="hover:bg-slate-900/40 transition-colors">
                      <td className="py-3.5 px-4 font-bold text-red-400">
                        {record.ip_address}
                      </td>
                      <td className="py-3.5 px-4 text-slate-300 max-w-xs truncate">
                        {record.reason}
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">
                          {record.attack_type || 'MANUAL'}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 text-slate-400 whitespace-nowrap">
                        {new Date(record.blocked_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </td>
                      <td className="py-3.5 px-4 text-slate-400 whitespace-nowrap">
                        {record.expires_at 
                          ? new Date(record.expires_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                          : 'Permanent'}
                      </td>
                      <td className="py-3.5 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          record.auto_blocked 
                            ? 'bg-cyan-950 text-cyan-300 border border-cyan-800' 
                            : 'bg-slate-800 text-slate-400'
                        }`}>
                          {record.auto_blocked ? 'AUTOMATED' : 'MANUAL'}
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          record.is_active 
                            ? 'bg-red-950 text-red-400 border border-red-800' 
                            : 'bg-slate-800 text-slate-400'
                        }`}>
                          {record.is_active ? 'ACTIVE DROP' : 'UNBLOCKED'}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        {record.is_active && (
                          <button
                            onClick={() => handleUnblock(record.ip_address)}
                            className="px-2.5 py-1 text-[11px] rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-red-400 border border-slate-700 transition-colors"
                          >
                            Unblock
                          </button>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        /* Agent Prevention Commands Table */
        <div className="space-y-4">
          <div className="flex items-center space-x-2 font-mono text-xs">
            <span className="text-slate-400">Filter Status:</span>
            {['', 'PENDING', 'SENT', 'EXECUTED', 'FAILED'].map((st) => (
              <button
                key={st}
                onClick={() => setStatusFilter(st)}
                className={`px-3 py-1 rounded-lg border ${
                  statusFilter === st
                    ? 'bg-cyan-950 border-cyan-500 text-cyan-300 font-bold'
                    : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-white'
                }`}
              >
                {st || 'ALL'}
              </button>
            ))}
          </div>

          <div className="rounded-xl bg-cyber-card/90 border border-slate-800 shadow-cyber-card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left font-mono text-xs">
                <thead className="text-[11px] text-slate-400 uppercase bg-slate-950/80 border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Cmd ID</th>
                    <th className="py-3 px-4">Target IP</th>
                    <th className="py-3 px-4">Action</th>
                    <th className="py-3 px-4">Generated Firewall Command</th>
                    <th className="py-3 px-4">Target Agent</th>
                    <th className="py-3 px-4">Execution State</th>
                    <th className="py-3 px-4">Executed At</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {commands.length === 0 ? (
                    <tr>
                      <td colSpan="7" className="py-8 text-center text-slate-400">
                        No dispatched prevention commands recorded.
                      </td>
                    </tr>
                  ) : (
                    commands.map((cmd) => (
                      <tr key={cmd.id} className="hover:bg-slate-900/40 transition-colors">
                        <td className="py-3.5 px-4 text-slate-400 font-bold">#{cmd.id}</td>
                        <td className="py-3.5 px-4 font-bold text-red-400">{cmd.target_ip}</td>
                        <td className="py-3.5 px-4">
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300">
                            {cmd.action}
                          </span>
                        </td>
                        <td className="py-3.5 px-4">
                          <code className="text-cyan-300 bg-slate-950 px-2 py-1 rounded border border-slate-800 text-[11px]">
                            {cmd.rule_command}
                          </code>
                        </td>
                        <td className="py-3.5 px-4 text-slate-300">
                          {cmd.agent_id ? `Agent #${cmd.agent_id}` : 'All Agents (Broadcast)'}
                        </td>
                        <td className="py-3.5 px-4">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                            cmd.status === 'EXECUTED'
                              ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                              : cmd.status === 'PENDING'
                              ? 'bg-amber-950 text-amber-400 border border-amber-800'
                              : cmd.status === 'SENT'
                              ? 'bg-cyan-950 text-cyan-300 border border-cyan-800'
                              : 'bg-red-950 text-red-400 border border-red-800'
                          }`}>
                            {cmd.status}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-slate-400 whitespace-nowrap">
                          {cmd.executed_at ? new Date(cmd.executed_at).toLocaleTimeString() : '-'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Manual Block Modal */}
      <BlockIPModal
        isOpen={isBlockModalOpen}
        onClose={() => setIsBlockModalOpen(false)}
        onBlocked={fetchBlocked}
      />
    </div>
  );
}
