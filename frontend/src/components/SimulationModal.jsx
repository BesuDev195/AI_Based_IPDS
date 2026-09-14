import React, { useState } from 'react';
import { 
  X, 
  Zap, 
  ShieldAlert, 
  CheckCircle2, 
  Flame, 
  Radio, 
  Layers, 
  Check, 
  AlertTriangle 
} from 'lucide-react';
import { simulationApi } from '../api';

export default function SimulationModal({ isOpen, onClose, onSimulationComplete }) {
  const [eventType, setEventType] = useState('DOS');
  const [count, setCount] = useState(1);
  const [autoPrevent, setAutoPrevent] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);

  if (!isOpen) return null;

  const handleRunSimulation = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);
    setResults(null);

    try {
      const data = await simulationApi.generate({
        event_type: eventType,
        count: Number(count),
        auto_prevent: autoPrevent
      });
      setResults(data);
      if (onSimulationComplete) onSimulationComplete();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to trigger simulation pipeline.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
      <div className="w-full max-w-2xl bg-cyber-card border border-cyan-500/30 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-800 bg-slate-950/60 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2 rounded-lg bg-red-950/60 border border-red-500/40 text-red-400">
              <Zap className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white font-mono">
                SYNTHETIC INTRUSION SIMULATOR
              </h2>
              <p className="text-xs text-slate-400 font-mono">
                Test the end-to-end ML detection and firewall prevention pipeline
              </p>
            </div>
          </div>
          <button 
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Form Body */}
        <div className="p-6 overflow-y-auto space-y-6">
          <form onSubmit={handleRunSimulation} className="space-y-5">
            {/* Event Category Selector */}
            <div>
              <label className="block text-xs font-mono text-slate-300 font-semibold mb-2 uppercase">
                Select Attack Vector
              </label>
              <div className="grid grid-cols-3 gap-3">
                <button
                  type="button"
                  onClick={() => setEventType('DOS')}
                  className={`p-3.5 rounded-xl border text-left transition-all ${
                    eventType === 'DOS'
                      ? 'bg-red-950/50 border-red-500 text-white shadow-glow-red'
                      : 'bg-slate-900/60 border-slate-800 text-slate-400 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center space-x-2 text-red-400 font-bold font-mono text-sm">
                    <Flame className="w-4 h-4" />
                    <span>DoS Flood</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1.5">
                    Volumetric SYN-flood traffic spike
                  </p>
                </button>

                <button
                  type="button"
                  onClick={() => setEventType('SCAN')}
                  className={`p-3.5 rounded-xl border text-left transition-all ${
                    eventType === 'SCAN'
                      ? 'bg-amber-950/50 border-amber-500 text-white shadow-lg shadow-amber-500/20'
                      : 'bg-slate-900/60 border-slate-800 text-slate-400 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center space-x-2 text-amber-400 font-bold font-mono text-sm">
                    <Radio className="w-4 h-4" />
                    <span>Port Scan</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1.5">
                    Reconnaissance port sweep probes
                  </p>
                </button>

                <button
                  type="button"
                  onClick={() => setEventType('NORMAL')}
                  className={`p-3.5 rounded-xl border text-left transition-all ${
                    eventType === 'NORMAL'
                      ? 'bg-emerald-950/50 border-emerald-500 text-white shadow-lg shadow-emerald-500/20'
                      : 'bg-slate-900/60 border-slate-800 text-slate-400 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center space-x-2 text-emerald-400 font-bold font-mono text-sm">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Normal Flow</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1.5">
                    Standard authorized web interaction
                  </p>
                </button>
              </div>
            </div>

            {/* Event Count & Prevention Options */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-mono text-slate-300 font-semibold mb-1.5 uppercase">
                  Flow Event Count (1 - 20)
                </label>
                <input
                  type="number"
                  min="1"
                  max="20"
                  value={count}
                  onChange={(e) => setCount(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-white text-sm font-mono focus:border-cyan-500 focus:outline-none"
                />
              </div>

              <div className="flex items-center mt-6">
                <label className="flex items-center space-x-3 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={autoPrevent}
                    onChange={(e) => setAutoPrevent(e.target.checked)}
                    className="w-4 h-4 rounded bg-slate-900 border-slate-700 text-cyan-500 focus:ring-0"
                  />
                  <div>
                    <span className="text-xs font-mono font-semibold text-slate-200">
                      Auto-Firewall Block
                    </span>
                    <p className="text-[11px] text-slate-400">
                      Queue iptables DROP command for attacker IP
                    </p>
                  </div>
                </label>
              </div>
            </div>

            {/* Submit Button */}
            <div className="flex justify-end pt-2">
              <button
                type="submit"
                disabled={isSubmitting}
                className="flex items-center space-x-2 px-5 py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-sm font-mono font-bold shadow-glow-cyan disabled:opacity-50 transition-all"
              >
                {isSubmitting ? (
                  <>
                    <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    <span>Executing Pipeline...</span>
                  </>
                ) : (
                  <>
                    <Zap className="w-4 h-4" />
                    <span>Generate & Ingest Traffic</span>
                  </>
                )}
              </button>
            </div>
          </form>

          {/* Error Message */}
          {error && (
            <div className="p-3.5 rounded-xl bg-red-950/80 border border-red-500/50 text-red-200 text-xs font-mono flex items-center space-x-2">
              <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Results Display */}
          {results && results.length > 0 && (
            <div className="space-y-3 pt-4 border-t border-slate-800">
              <h3 className="text-xs font-mono font-bold text-cyan-400 uppercase tracking-wider flex items-center space-x-2">
                <Layers className="w-4 h-4" />
                <span>Detection & Mitigation Outcomes ({results.length} Events)</span>
              </h3>

              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {results.map((res, index) => (
                  <div
                    key={index}
                    className="p-3 rounded-lg bg-slate-950/70 border border-slate-800 font-mono text-xs flex items-center justify-between"
                  >
                    <div>
                      <div className="flex items-center space-x-2">
                        <span className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                          res.is_attack 
                            ? 'bg-red-950 text-red-400 border border-red-800' 
                            : 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                        }`}>
                          {res.prediction}
                        </span>
                        <span className="text-slate-300 font-semibold">{res.source_ip}</span>
                        <span className="text-slate-500">→</span>
                        <span className="text-slate-400">{res.destination_ip}</span>
                      </div>
                      <p className="text-[11px] text-slate-400 mt-1">
                        {res.reason} (Confidence: {(res.confidence * 100).toFixed(1)}%)
                      </p>
                    </div>

                    <div className="text-right shrink-0 ml-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        res.action_taken === 'BLOCKED'
                          ? 'bg-red-900/60 text-red-300 border border-red-700'
                          : res.action_taken === 'ALERT_ONLY'
                          ? 'bg-amber-900/60 text-amber-300 border border-amber-700'
                          : 'bg-slate-800 text-slate-400'
                      }`}>
                        {res.action_taken}
                      </span>
                      {res.command_id && (
                        <div className="text-[10px] text-cyan-400 mt-1">
                          Cmd #{res.command_id} Queued
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
