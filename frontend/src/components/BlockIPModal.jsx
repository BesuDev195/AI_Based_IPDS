import React, { useState } from 'react';
import { X, ShieldAlert, AlertTriangle, CheckCircle } from 'lucide-react';
import { preventionApi } from '../api';

export default function BlockIPModal({ isOpen, onClose, onBlocked }) {
  const [ipAddress, setIpAddress] = useState('');
  const [reason, setReason] = useState('Manual SOC containment');
  const [attackType, setAttackType] = useState('DoS');
  const [durationMinutes, setDurationMinutes] = useState(60);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState(null);

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);

    try {
      await preventionApi.blockIP({
        ip_address: ipAddress.trim(),
        reason: reason.trim(),
        attack_type: attackType,
        duration_minutes: Number(durationMinutes)
      });
      if (onBlocked) onBlocked();
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to block IP address. Verify IP format.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
      <div className="w-full max-w-md bg-cyber-card border border-red-500/30 rounded-2xl shadow-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-800 bg-slate-950/60 flex items-center justify-between">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-lg bg-red-950/60 border border-red-500/40 text-red-400">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <h2 className="text-base font-bold text-white font-mono">
              MANUAL FIREWALL BLOCK
            </h2>
          </div>
          <button 
            onClick={onClose}
            className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-red-950/80 border border-red-500/50 text-red-200 text-xs font-mono flex items-center space-x-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div>
            <label className="block text-xs font-mono text-slate-300 font-semibold mb-1 uppercase">
              Target IP Address
            </label>
            <input
              type="text"
              required
              placeholder="e.g. 198.51.100.42"
              value={ipAddress}
              onChange={(e) => setIpAddress(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-sm font-mono focus:border-red-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-mono text-slate-300 font-semibold mb-1 uppercase">
              Reason / Incident Note
            </label>
            <input
              type="text"
              required
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-sm font-mono focus:border-red-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-mono text-slate-300 font-semibold mb-1 uppercase">
                Attack Category
              </label>
              <select
                value={attackType}
                onChange={(e) => setAttackType(e.target.value)}
                className="w-full px-3 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-sm font-mono focus:border-red-500 focus:outline-none"
              >
                <option value="DoS">DoS</option>
                <option value="PortScan">PortScan</option>
                <option value="BruteForce">BruteForce</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-mono text-slate-300 font-semibold mb-1 uppercase">
                Duration (Minutes)
              </label>
              <select
                value={durationMinutes}
                onChange={(e) => setDurationMinutes(e.target.value)}
                className="w-full px-3 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-sm font-mono focus:border-red-500 focus:outline-none"
              >
                <option value="15">15 Minutes</option>
                <option value="30">30 Minutes</option>
                <option value="60">1 Hour</option>
                <option value="1440">24 Hours</option>
                <option value="0">Indefinite (0)</option>
              </select>
            </div>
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
              className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-500 text-white text-xs font-mono font-bold shadow-glow-red disabled:opacity-50"
            >
              {isSubmitting ? 'Dispatching...' : 'Confirm Block'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
