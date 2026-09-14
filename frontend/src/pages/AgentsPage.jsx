import React, { useState, useEffect } from 'react';
import { 
  Server, 
  Plus, 
  RefreshCw, 
  Trash2, 
  Activity, 
  CheckCircle, 
  Clock, 
  AlertCircle,
  Copy,
  Check
} from 'lucide-react';
import { agentsApi } from '../api';
import RegisterAgentModal from '../components/RegisterAgentModal';

export default function AgentsPage() {
  const [agents, setAgents] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isRegisterModalOpen, setIsRegisterModalOpen] = useState(false);
  const [copiedId, setCopiedId] = useState(null);

  const fetchAgents = async () => {
    setIsLoading(true);
    try {
      const data = await agentsApi.getAgents({ page: 1, page_size: 50 });
      setAgents(data.items || []);
    } catch (err) {
      console.error('Failed to load agents:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchAgents();
  }, []);

  const handleDeactivate = async (agent) => {
    if (!window.confirm(`Revoke authentication and deactivate Agent "${agent.name}"?`)) return;
    try {
      await agentsApi.deactivateAgent(agent.id);
      fetchAgents();
    } catch (err) {
      console.error('Failed to deactivate agent:', err);
    }
  };

  const handleCopyUUID = (uuid) => {
    navigator.clipboard.writeText(uuid);
    setCopiedId(uuid);
    setTimeout(() => setCopiedId(null), 2000);
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <Server className="w-6 h-6 text-indigo-400" />
            <span>Target Server IPDS Agents</span>
          </h1>
          <p className="text-xs text-slate-400 font-mono mt-1">
            Distributed sensor agents running on target servers executing iptables rules
          </p>
        </div>

        <div className="flex items-center space-x-2 self-start sm:self-auto">
          <button
            onClick={fetchAgents}
            disabled={isLoading}
            className="p-2 rounded-lg bg-slate-900 border border-slate-700 text-slate-300 hover:text-cyan-400 flex items-center space-x-1.5 text-xs font-mono"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          <button
            onClick={() => setIsRegisterModalOpen(true)}
            className="px-3 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-mono text-xs font-bold shadow-glow-cyan flex items-center space-x-1.5"
          >
            <Plus className="w-4 h-4" />
            <span>Enroll New Agent</span>
          </button>
        </div>
      </div>

      {/* Agents Grid */}
      {agents.length === 0 ? (
        <div className="p-12 text-center rounded-2xl bg-cyber-card/80 border border-slate-800 text-slate-400 font-mono text-xs">
          <Server className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <p className="text-sm font-semibold text-white">No Target Server Agents Registered</p>
          <p className="mt-1 max-w-sm mx-auto text-slate-400">
            Click "Enroll New Agent" to generate API credentials for your target Linux servers.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {agents.map((agent) => (
            <div
              key={agent.id}
              className="p-5 rounded-xl bg-cyber-card/90 backdrop-blur-md border border-slate-800/80 shadow-cyber-card space-y-4 font-mono text-xs hover:border-slate-700 transition-all"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center space-x-2.5">
                  <div className={`p-2 rounded-lg border ${
                    agent.status === 'ACTIVE'
                      ? 'bg-emerald-950/60 border-emerald-500/40 text-emerald-400'
                      : agent.status === 'DISCONNECTED'
                      ? 'bg-amber-950/60 border-amber-500/40 text-amber-400'
                      : 'bg-slate-900 border-slate-800 text-slate-500'
                  }`}>
                    <Server className="w-4 h-4" />
                  </div>
                  <div>
                    <h2 className="text-sm font-bold text-white tracking-wide">{agent.name}</h2>
                    <span className="text-[11px] text-cyan-400">{agent.ip_address}</span>
                  </div>
                </div>

                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                  agent.status === 'ACTIVE'
                    ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                    : agent.status === 'DISCONNECTED'
                    ? 'bg-amber-950 text-amber-400 border border-amber-800'
                    : 'bg-slate-800 text-slate-400'
                }`}>
                  {agent.status}
                </span>
              </div>

              {/* Agent Details */}
              <div className="p-3 rounded-lg bg-slate-950/70 border border-slate-800 space-y-1.5 text-[11px]">
                <div className="flex justify-between">
                  <span className="text-slate-500">Hostname:</span>
                  <span className="text-slate-300 truncate max-w-[150px]">{agent.hostname || 'N/A'}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-500">UUID:</span>
                  <button
                    onClick={() => handleCopyUUID(agent.agent_uuid)}
                    className="text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
                  >
                    <span className="truncate max-w-[120px]">{agent.agent_uuid}</span>
                    {copiedId === agent.agent_uuid ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                  </button>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Last Seen:</span>
                  <span className="text-slate-300">
                    {agent.last_heartbeat ? new Date(agent.last_heartbeat).toLocaleTimeString() : 'Never'}
                  </span>
                </div>
              </div>

              {/* Actions */}
              <div className="flex justify-end pt-1">
                {agent.is_active && (
                  <button
                    onClick={() => handleDeactivate(agent)}
                    className="px-3 py-1.5 rounded bg-slate-900 hover:bg-red-950/80 text-slate-400 hover:text-red-400 border border-slate-800 hover:border-red-800/50 transition-colors text-[11px] flex items-center space-x-1.5"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    <span>Deactivate</span>
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Enroll Modal */}
      <RegisterAgentModal
        isOpen={isRegisterModalOpen}
        onClose={() => setIsRegisterModalOpen(false)}
        onRegistered={fetchAgents}
      />
    </div>
  );
}
