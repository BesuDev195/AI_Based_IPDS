import React from 'react';
import { X, Network, ShieldAlert, CheckCircle2, Clock, Hash, Cpu } from 'lucide-react';

export default function LogDetailModal({ log, onClose }) {
  if (!log) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
      <div className="w-full max-w-2xl bg-neutral-900 border border-neutral-700 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="px-6 py-4 border-b border-neutral-800 bg-neutral-950/80 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="p-2 rounded-lg bg-red-950/60 border border-red-500/40 text-red-400">
              <Network className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h2 className="text-base font-bold text-white font-mono">
                  NETWORK FLOW #{log.id}
                </h2>
                <span className={`text-[10px] px-2 py-0.5 rounded font-bold font-mono ${
                  log.is_attack 
                    ? 'bg-red-950 text-red-400 border border-red-800' 
                    : 'bg-neutral-800 text-neutral-200 border border-neutral-700'
                }`}>
                  {log.prediction}
                </span>
              </div>
              <p className="text-xs text-neutral-400 font-mono">
                {new Date(log.created_at).toLocaleString()}
              </p>
            </div>
          </div>
          <button 
            onClick={onClose}
            className="p-1 rounded-lg text-neutral-400 hover:text-white hover:bg-neutral-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto space-y-6 font-mono text-xs">
          {/* Flow Endpoints Card */}
          <div className="p-4 rounded-xl bg-neutral-950 border border-neutral-800 grid grid-cols-2 gap-4">
            <div>
              <span className="text-[11px] text-neutral-500 uppercase">Source Endpoint</span>
              <div className="text-sm font-bold text-neutral-200 mt-1">
                {log.source_ip}:{log.source_port}
              </div>
            </div>
            <div>
              <span className="text-[11px] text-neutral-500 uppercase">Destination Endpoint</span>
              <div className="text-sm font-bold text-white mt-1">
                {log.destination_ip}:{log.destination_port}
              </div>
            </div>
          </div>

          {/* Telemetry Metrics */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 rounded-lg bg-neutral-900 border border-neutral-800">
              <span className="text-neutral-400">Protocol</span>
              <div className="text-sm font-bold text-white mt-0.5">{log.protocol}</div>
            </div>
            <div className="p-3 rounded-lg bg-neutral-900 border border-neutral-800">
              <span className="text-neutral-400">TCP Flags</span>
              <div className="text-sm font-bold text-amber-400 mt-0.5">{log.tcp_flags || 'N/A'}</div>
            </div>
            <div className="p-3 rounded-lg bg-neutral-900 border border-neutral-800">
              <span className="text-neutral-400">Duration</span>
              <div className="text-sm font-bold text-neutral-200 mt-0.5">{log.flow_duration}s</div>
            </div>
            <div className="p-3 rounded-lg bg-neutral-900 border border-neutral-800">
              <span className="text-neutral-400">Packets / Bytes</span>
              <div className="text-sm font-bold text-white mt-0.5">
                {log.packet_count} / {log.byte_count} B
              </div>
            </div>
          </div>

          {/* Machine Learning Inference Card */}
          <div className="p-4 rounded-xl bg-neutral-950 border border-neutral-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-red-400 uppercase flex items-center space-x-1.5">
                <Cpu className="w-4 h-4" />
                <span>ML Inference Evaluation</span>
              </span>
              <span className="text-xs font-bold text-white">
                Confidence: {log.confidence ? (log.confidence * 100).toFixed(1) : 0}%
              </span>
            </div>
            <div className="w-full bg-neutral-800 h-2 rounded-full overflow-hidden">
              <div 
                className={`h-full ${log.is_attack ? 'bg-red-500' : 'bg-neutral-300'}`}
                style={{ width: `${Math.min(100, Math.max(10, (log.confidence || 0) * 100))}%` }}
              />
            </div>
          </div>

          {/* Raw Features (JSON) */}
          {log.raw_features && (
            <div>
              <span className="text-xs font-bold text-neutral-400 uppercase mb-2 block">
                Extracted Feature Vector
              </span>
              <pre className="p-3 rounded-xl bg-neutral-950 border border-neutral-800 text-[11px] text-neutral-300 overflow-x-auto">
                {JSON.stringify(log.raw_features, null, 2)}
              </pre>
            </div>
          )}

          {/* Raw Log String */}
          {log.raw_log && (
            <div>
              <span className="text-xs font-bold text-neutral-400 uppercase mb-2 block">
                Ingested Raw Log Message
              </span>
              <pre className="p-3 rounded-xl bg-neutral-950 border border-neutral-800 text-[11px] text-neutral-300 overflow-x-auto whitespace-pre-wrap">
                {log.raw_log}
              </pre>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-neutral-800 bg-neutral-950 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-lg bg-neutral-800 hover:bg-neutral-700 text-white text-xs font-mono font-bold transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
