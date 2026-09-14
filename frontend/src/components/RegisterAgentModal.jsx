import React, { useState } from 'react';
import { X, Server, Copy, Check, KeyRound, AlertCircle } from 'lucide-react';
import { agentsApi } from '../api';

export default function RegisterAgentModal({ isOpen, onClose, onRegistered }) {
  const [name, setName] = useState('');
  const [ipAddress, setIpAddress] = useState('');
  const [hostname, setHostname] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [createdAgent, setCreatedAgent] = useState(null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState(null);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);

    try {
      const data = await agentsApi.registerAgent({
        name: name.trim(),
        ip_address: ipAddress.trim(),
        hostname: hostname.trim() || undefined
      });
      setCreatedAgent(data);
      if (onRegistered) onRegistered();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to register IPDS Agent. Verify IP format.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCopy = () => {
    if (createdAgent?.api_key) {
      navigator.clipboard.writeText(createdAgent.api_key);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
      <div className="w-full max-w-lg bg-cyber-card border border-cyan-500/30 rounded-2xl shadow-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-800 bg-slate-950/60 flex items-center justify-between">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-lg bg-cyan-950/60 border border-cyan-500/40 text-cyan-400">
              <Server className="w-5 h-5" />
            </div>
            <h2 className="text-base font-bold text-white font-mono">
              ENROLL TARGET IPDS AGENT
            </h2>
          </div>
          <button 
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6">
          {createdAgent ? (
            <div className="space-y-4">
              <div className="p-4 rounded-xl bg-emerald-950/40 border border-emerald-500/40 text-emerald-300 text-xs font-mono">
                <div className="font-bold flex items-center space-x-1.5 text-emerald-400">
                  <Check className="w-4 h-4" />
                  <span>Agent Successfully Enrolled!</span>
                </div>
                <p className="mt-1 text-slate-300">
                  Agent <span className="text-white font-semibold">{createdAgent.name}</span> ({createdAgent.agent_uuid})
                </p>
              </div>

              {/* API Key Box */}
              <div className="p-4 rounded-xl bg-slate-950 border border-cyan-500/40 space-y-2 font-mono">
                <div className="flex items-center justify-between text-xs text-cyan-400 font-bold uppercase">
                  <span className="flex items-center space-x-1">
                    <KeyRound className="w-3.5 h-3.5" />
                    <span>Agent Secret Authentication Key</span>
                  </span>
                  <span className="text-[10px] text-amber-400">Shown Once Only</span>
                </div>
                <div className="flex items-center justify-between bg-slate-900 px-3 py-2 rounded-lg border border-slate-700">
                  <span className="text-xs text-white break-all select-all font-mono">
                    {createdAgent.api_key}
                  </span>
                  <button
                    onClick={handleCopy}
                    className="ml-2 px-2.5 py-1 text-xs rounded bg-cyan-950 border border-cyan-500/50 text-cyan-300 hover:bg-cyan-900 flex items-center space-x-1 shrink-0"
                  >
                    {copied ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                    <span>{copied ? 'Copied' : 'Copy'}</span>
                  </button>
                </div>
                <p className="text-[11px] text-slate-400 mt-1">
                  Configure this key in the Target Server IPDS Agent's <code className="text-cyan-300">X-Agent-Key</code> header or environment variable.
                </p>
              </div>

              <div className="flex justify-end pt-2">
                <button
                  onClick={onClose}
                  className="px-5 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-white text-xs font-mono font-bold"
                >
                  Done
                </button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              {error && (
                <div className="p-3 rounded-lg bg-red-950/80 border border-red-500/50 text-red-200 text-xs font-mono flex items-center space-x-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <div>
                <label className="block text-xs font-mono text-slate-300 font-semibold mb-1 uppercase">
                  Agent Name / Identifier
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. web-server-node-01"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-sm font-mono focus:border-cyan-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-mono text-slate-300 font-semibold mb-1 uppercase">
                  Target Server IP Address
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 10.0.0.15"
                  value={ipAddress}
                  onChange={(e) => setIpAddress(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-sm font-mono focus:border-cyan-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-mono text-slate-300 font-semibold mb-1 uppercase">
                  Hostname (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. prod-api-gateway.corp"
                  value={hostname}
                  onChange={(e) => setHostname(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-sm font-mono focus:border-cyan-500 focus:outline-none"
                />
              </div>

              <div className="flex justify-end space-x-2 pt-3 border-t border-slate-800">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-4 py-2 text-xs font-mono text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-mono font-bold shadow-glow-cyan disabled:opacity-50"
                >
                  {isSubmitting ? 'Registering...' : 'Enroll Agent'}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
