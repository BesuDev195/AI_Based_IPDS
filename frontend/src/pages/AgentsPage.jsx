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

  const handleDelete = async (agent) => {
    if (!window.confirm(`Are you sure you want to completely delete Agent "${agent.name}"?`)) return;
    try {
      await agentsApi.deactivateAgent(agent.id);
      fetchAgents();
    } catch (err) {
      console.error('Failed to delete agent:', err);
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
            <Server className="w-6 h-6 text-red-500" />
            <span>Agent Servers</span>
          </h1>
          <p className="text-xs text-neutral-400 font-mono mt-1">
            Distributed sensor agents running on agent servers executing iptables rules
          </p>
        </div>

        <div className="flex items-center space-x-2 self-start sm:self-auto">
          <button
            onClick={fetchAgents}
            disabled={isLoading}
            className="p-2 rounded-lg bg-neutral-900 border border-neutral-700 text-neutral-300 hover:text-white flex items-center space-x-1.5 text-xs font-mono transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>

          <button
            onClick={() => setIsRegisterModalOpen(true)}
            className="px-3 py-2 rounded-lg bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white font-mono text-xs font-bold shadow-md shadow-red-950/40 flex items-center space-x-1.5 transition-all"
          >
            <Plus className="w-4 h-4" />
            <span>Enroll New Agent</span>
          </button>
        </div>
      </div>

      {/* Agents Grid */}
      {agents.length === 0 ? (
        <div className="p-12 text-center rounded-2xl bg-neutral-900/80 border border-neutral-800 text-neutral-400 font-mono text-xs">
          <Server className="w-12 h-12 text-neutral-600 mx-auto mb-3" />
          <p className="text-sm font-semibold text-white">No Agent Servers Registered</p>
          <p className="mt-1 max-w-sm mx-auto text-neutral-400">
            Click "Enroll New Agent" to generate API credentials for your target Linux servers.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {agents.map((agent) => {
            const isActive = agent.status === 'ACTIVE' && agent.is_active;

            return (
              <div
                key={agent.id}
                className={`relative overflow-hidden p-5 rounded-xl border shadow-lg space-y-4 font-mono text-xs transition-all duration-300 ${
                  isActive
                    ? 'bg-gradient-to-br from-emerald-950/40 via-neutral-900/95 to-neutral-900 border-emerald-500/40 shadow-emerald-950/50 hover:border-emerald-500/70 hover:shadow-emerald-950/70'
                    : 'bg-gradient-to-br from-red-950/40 via-neutral-900/95 to-neutral-900 border-red-500/40 shadow-red-950/50 hover:border-red-500/70 hover:shadow-red-950/70'
                }`}
              >
                {/* Glowing Ambient Light in the Background */}
                <div 
                  className={`absolute -top-12 -right-12 w-36 h-36 rounded-full blur-2xl pointer-events-none animate-pulse ${
                    isActive ? 'bg-emerald-500/20' : 'bg-red-500/20'
                  }`} 
                />
                <div 
                  className={`absolute -bottom-8 -left-8 w-24 h-24 rounded-full blur-xl pointer-events-none ${
                    isActive ? 'bg-emerald-500/10' : 'bg-red-500/10'
                  }`} 
                />

                {/* Card Header & Status */}
                <div className="relative z-10 flex items-start justify-between">
                  <div className="flex items-center space-x-2.5">
                    <div className={`p-2 rounded-lg border transition-colors ${
                      isActive
                        ? 'bg-emerald-950/70 border-emerald-500/50 text-emerald-400 shadow-sm shadow-emerald-950/60'
                        : 'bg-red-950/70 border-red-500/50 text-red-400 shadow-sm shadow-red-950/60'
                    }`}>
                      <Server className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="flex items-center space-x-1.5">
                        <span className="relative flex h-2 w-2">
                          <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
                            isActive ? 'bg-emerald-400' : 'bg-red-400'
                          }`} />
                          <span className={`relative inline-flex rounded-full h-2 w-2 ${
                            isActive ? 'bg-emerald-500' : 'bg-red-500'
                          }`} />
                        </span>
                        <h2 className="text-sm font-bold text-white tracking-wide">{agent.name}</h2>
                      </div>
                      <span className="text-[11px] text-neutral-300 font-semibold">{agent.ip_address}</span>
                    </div>
                  </div>

                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold flex items-center space-x-1 border shadow-sm ${
                    isActive
                      ? 'bg-emerald-950/90 text-emerald-300 border-emerald-500/50 shadow-emerald-950/40'
                      : 'bg-red-950/90 text-red-300 border-red-500/50 shadow-red-950/40'
                  }`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${isActive ? 'bg-emerald-400 animate-pulse' : 'bg-red-400'}`} />
                    <span>{agent.status}</span>
                  </span>
                </div>

                {/* Agent Details */}
                <div className="relative z-10 p-3 rounded-lg bg-neutral-950/80 border border-neutral-800 space-y-1.5 text-[11px]">
                  <div className="flex justify-between">
                    <span className="text-neutral-500">Hostname:</span>
                    <span className="text-neutral-300 truncate max-w-[150px]">{agent.hostname || 'N/A'}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-neutral-500">UUID:</span>
                    <button
                      onClick={() => handleCopyUUID(agent.agent_uuid)}
                      className="text-red-400 hover:text-red-300 flex items-center space-x-1"
                    >
                      <span className="truncate max-w-[120px]">{agent.agent_uuid}</span>
                      {copiedId === agent.agent_uuid ? <Check className="w-3 h-3 text-red-400" /> : <Copy className="w-3 h-3" />}
                    </button>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-500">Last Seen:</span>
                    <span className="text-neutral-300">
                      {agent.last_heartbeat ? new Date(agent.last_heartbeat).toLocaleTimeString() : 'Never'}
                    </span>
                  </div>
                </div>

                {/* Actions */}
                <div className="relative z-10 flex justify-end pt-1">
                  <button
                    onClick={() => handleDelete(agent)}
                    className="px-3 py-1.5 rounded bg-neutral-900/90 hover:bg-red-950/90 text-neutral-400 hover:text-red-400 border border-neutral-800 hover:border-red-800/60 transition-colors text-[11px] flex items-center space-x-1.5 shadow-sm"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    <span>Delete</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Enroll Modal */}
      {isRegisterModalOpen && (
        <RegisterAgentModal
          isOpen={isRegisterModalOpen}
          onClose={() => setIsRegisterModalOpen(false)}
          onRegistered={fetchAgents}
        />
      )}
    </div>
  );
}
