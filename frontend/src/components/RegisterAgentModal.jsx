import React, { useState, useEffect } from 'react';
import { X, Server, Copy, Check, KeyRound, AlertCircle, Plus } from 'lucide-react';
import { agentsApi } from '../api';

export default function RegisterAgentModal({ isOpen, onClose, onRegistered }) {
  const [name, setName] = useState('');
  const [ipAddress, setIpAddress] = useState('');
  const [hostname, setHostname] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [createdAgent, setCreatedAgent] = useState(null);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState(null);

  const resetForm = () => {
    setName('');
    setIpAddress('');
    setHostname('');
    setIsSubmitting(false);
    setCreatedAgent(null);
    setCopied(false);
    setError(null);
  };

  // Reset form whenever the modal opens
  useEffect(() => {
    if (isOpen) {
      resetForm();
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleClose = () => {
    resetForm();
    onClose();
  };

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
      <div className="w-full max-w-lg bg-neutral-900 border border-neutral-700 rounded-2xl shadow-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-neutral-800 bg-neutral-950/80 flex items-center justify-between">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-lg bg-red-950/60 border border-red-500/40 text-red-400">
              <Server className="w-5 h-5" />
            </div>
            <h2 className="text-base font-bold text-white font-mono">
              ENROLL AGENT DEVICE
            </h2>
          </div>
          <button 
            onClick={handleClose}
            className="p-1 rounded-lg text-neutral-400 hover:text-white hover:bg-neutral-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6">
          {createdAgent ? (
            <div className="space-y-4">
              <div className="p-4 rounded-xl bg-neutral-950 border border-neutral-800 text-neutral-300 text-xs font-mono">
                <div className="font-bold flex items-center justify-between text-white">
                  <div className="flex items-center space-x-1.5">
                    <Check className={`w-4 h-4 ${createdAgent.status === 'ACTIVE' ? 'text-emerald-500' : 'text-amber-500'}`} />
                    <span>Agent Successfully Enrolled!</span>
                  </div>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${
                    createdAgent.status === 'ACTIVE'
                      ? 'bg-emerald-950/90 text-emerald-300 border-emerald-500/50'
                      : 'bg-red-950/90 text-red-300 border-red-500/50'
                  }`}>
                    {createdAgent.status === 'ACTIVE' ? '● PING: ACTIVE' : '● PING: OFF'}
                  </span>
                </div>
                <p className="mt-1.5 text-neutral-400">
                  Agent <span className="text-white font-semibold">{createdAgent.name}</span> ({createdAgent.ip_address}) — {
                    createdAgent.status === 'ACTIVE'
                      ? 'Device is online and responded to ping check.'
                      : 'Device is currently unreachable via ping (marked OFF).'
                  }
                </p>
              </div>

              {/* API Key Box */}
              <div className="p-4 rounded-xl bg-neutral-950 border border-red-500/40 space-y-2 font-mono">
                <div className="flex items-center justify-between text-xs text-red-400 font-bold uppercase">
                  <span className="flex items-center space-x-1">
                    <KeyRound className="w-3.5 h-3.5" />
                    <span>Agent Secret Authentication Key</span>
                  </span>
                  <span className="text-[10px] text-amber-400">Shown Once Only</span>
                </div>
                <div className="flex items-center justify-between bg-neutral-900 px-3 py-2 rounded-lg border border-neutral-700">
                  <span className="text-xs text-white break-all select-all font-mono">
                    {createdAgent.api_key}
                  </span>
                  <button
                    onClick={handleCopy}
                    className="ml-2 px-2.5 py-1 text-xs rounded bg-red-950/80 border border-red-500/50 text-white hover:bg-red-900 flex items-center space-x-1 shrink-0 transition-colors"
                  >
                    {copied ? <Check className="w-3 h-3 text-red-400" /> : <Copy className="w-3 h-3" />}
                    <span>{copied ? 'Copied' : 'Copy'}</span>
                  </button>
                </div>
                <p className="text-[11px] text-neutral-400 mt-1">
                  Configure this key in the Agent Device's <code className="text-white bg-neutral-900 px-1 py-0.5 rounded">X-Agent-Key</code> header or environment variable.
                </p>
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={resetForm}
                  className="px-4 py-2 rounded-lg bg-neutral-800 hover:bg-neutral-700 text-neutral-300 hover:text-white text-xs font-mono font-semibold transition-colors flex items-center space-x-1.5"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Enroll Another</span>
                </button>
                <button
                  type="button"
                  onClick={handleClose}
                  className="px-5 py-2 rounded-lg bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white text-xs font-mono font-bold shadow-md shadow-red-950/40 transition-all"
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
                <label className="block text-xs font-mono text-neutral-300 font-semibold mb-1 uppercase">
                  Agent Device Name / Identifier
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. pc-workstation-01, web-node"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-lg bg-neutral-950 border border-neutral-700 text-white text-sm font-mono focus:border-red-500 focus:outline-none transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-mono text-neutral-300 font-semibold mb-1 uppercase">
                  Agent Device IP Address
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 10.0.0.15"
                  value={ipAddress}
                  onChange={(e) => setIpAddress(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-lg bg-neutral-950 border border-neutral-700 text-white text-sm font-mono focus:border-red-500 focus:outline-none transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-mono text-neutral-300 font-semibold mb-1 uppercase">
                  Hostname (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. prod-api-gateway.corp"
                  value={hostname}
                  onChange={(e) => setHostname(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-lg bg-neutral-950 border border-neutral-700 text-white text-sm font-mono focus:border-red-500 focus:outline-none transition-colors"
                />
              </div>

              <div className="flex justify-end space-x-2 pt-3 border-t border-neutral-800">
                <button
                  type="button"
                  onClick={handleClose}
                  className="px-4 py-2 text-xs font-mono text-neutral-400 hover:text-white transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="px-4 py-2 rounded-lg bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white text-xs font-mono font-bold shadow-md shadow-red-950/40 disabled:opacity-50 transition-all"
                >
                  {isSubmitting ? 'Pinging & Enrolling...' : 'Enroll Agent'}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
