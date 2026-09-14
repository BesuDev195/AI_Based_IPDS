import React, { useState } from 'react';
import { 
  Crosshair, 
  Zap, 
  CheckCircle2, 
  ShieldAlert, 
  Cpu, 
  Terminal, 
  Layers, 
  RotateCcw 
} from 'lucide-react';
import { detectionApi } from '../api';

export default function FlowInspectorPage() {
  const [formData, setFormData] = useState({
    source_ip: '198.51.100.33',
    destination_ip: '10.0.0.1',
    source_port: 54321,
    destination_port: 80,
    protocol: 'TCP',
    flow_duration: 0.3,
    packet_count: 4500,
    byte_count: 270000,
    tcp_flags: 'SYN',
    auto_prevent: false
  });

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const setPreset = (type) => {
    if (type === 'DOS') {
      setFormData({
        source_ip: '198.51.100.88',
        destination_ip: '10.0.0.1',
        source_port: 49999,
        destination_port: 80,
        protocol: 'TCP',
        flow_duration: 0.2,
        packet_count: 5000,
        byte_count: 300000,
        tcp_flags: 'SYN',
        auto_prevent: false
      });
    } else if (type === 'SCAN') {
      setFormData({
        source_ip: '203.0.113.77',
        destination_ip: '10.0.0.1',
        source_port: 60001,
        destination_port: 22,
        protocol: 'TCP',
        flow_duration: 0.03,
        packet_count: 1,
        byte_count: 44,
        tcp_flags: 'SYN',
        auto_prevent: false
      });
    } else {
      setFormData({
        source_ip: '192.168.1.105',
        destination_ip: '10.0.0.1',
        source_port: 51234,
        destination_port: 443,
        protocol: 'TCP',
        flow_duration: 3.5,
        packet_count: 25,
        byte_count: 4200,
        tcp_flags: 'ACK',
        auto_prevent: false
      });
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsAnalyzing(true);
    setError(null);
    setResult(null);

    try {
      const payload = {
        source_ip: formData.source_ip.trim(),
        destination_ip: formData.destination_ip.trim(),
        source_port: Number(formData.source_port),
        destination_port: Number(formData.destination_port),
        protocol: formData.protocol.toUpperCase(),
        flow_duration: Number(formData.flow_duration),
        packet_count: Number(formData.packet_count),
        byte_count: Number(formData.byte_count),
        tcp_flags: formData.tcp_flags.trim(),
      };
      const res = await detectionApi.analyzeEvent(payload, formData.auto_prevent);
      setResult(res);
    } catch (err) {
      setError(err.response?.data?.detail || 'Analysis request failed.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
          <Crosshair className="w-6 h-6 text-cyan-400" />
          <span>Interactive Flow Inspector & ML Sandbox</span>
        </h1>
        <p className="text-xs text-slate-400 font-mono mt-1">
          Manually construct network flows, inspect feature extraction, and test ML classification
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Form Column */}
        <div className="lg:col-span-7 space-y-4">
          {/* Presets Bar */}
          <div className="p-3.5 rounded-xl bg-cyber-card/90 border border-slate-800 flex items-center justify-between font-mono text-xs">
            <span className="text-slate-400">Quick Test Vector:</span>
            <div className="flex items-center space-x-2">
              <button
                type="button"
                onClick={() => setPreset('DOS')}
                className="px-2.5 py-1 rounded bg-red-950/70 border border-red-800/60 text-red-300 hover:bg-red-900"
              >
                DoS Flood
              </button>
              <button
                type="button"
                onClick={() => setPreset('SCAN')}
                className="px-2.5 py-1 rounded bg-amber-950/70 border border-amber-800/60 text-amber-300 hover:bg-amber-900"
              >
                PortScan Probe
              </button>
              <button
                type="button"
                onClick={() => setPreset('NORMAL')}
                className="px-2.5 py-1 rounded bg-emerald-950/70 border border-emerald-800/60 text-emerald-300 hover:bg-emerald-900"
              >
                Normal Flow
              </button>
            </div>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="p-5 rounded-xl bg-cyber-card/90 border border-slate-800 shadow-cyber-card space-y-4 font-mono text-xs">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">Source IP</label>
                <input
                  type="text"
                  required
                  value={formData.source_ip}
                  onChange={e => setFormData({ ...formData, source_ip: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">Source Port</label>
                <input
                  type="number"
                  required
                  value={formData.source_port}
                  onChange={e => setFormData({ ...formData, source_port: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">Destination IP</label>
                <input
                  type="text"
                  required
                  value={formData.destination_ip}
                  onChange={e => setFormData({ ...formData, destination_ip: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">Destination Port</label>
                <input
                  type="number"
                  required
                  value={formData.destination_port}
                  onChange={e => setFormData({ ...formData, destination_port: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">Protocol</label>
                <select
                  value={formData.protocol}
                  onChange={e => setFormData({ ...formData, protocol: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                >
                  <option value="TCP">TCP</option>
                  <option value="UDP">UDP</option>
                  <option value="ICMP">ICMP</option>
                </select>
              </div>
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">TCP Flags</label>
                <input
                  type="text"
                  value={formData.tcp_flags}
                  placeholder="SYN, ACK..."
                  onChange={e => setFormData({ ...formData, tcp_flags: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">Duration (s)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={formData.flow_duration}
                  onChange={e => setFormData({ ...formData, flow_duration: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">Packet Count</label>
                <input
                  type="number"
                  required
                  value={formData.packet_count}
                  onChange={e => setFormData({ ...formData, packet_count: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="text-slate-400 font-semibold mb-1 block uppercase">Byte Count</label>
                <input
                  type="number"
                  required
                  value={formData.byte_count}
                  onChange={e => setFormData({ ...formData, byte_count: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white focus:border-cyan-500 focus:outline-none"
                />
              </div>
            </div>

            <div className="pt-2">
              <label className="flex items-center space-x-2.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.auto_prevent}
                  onChange={e => setFormData({ ...formData, auto_prevent: e.target.checked })}
                  className="w-4 h-4 rounded bg-slate-950 border-slate-700 text-cyan-500 focus:ring-0"
                />
                <span className="text-slate-300">Dispatch Automated Firewall Block if Intrusion Detected</span>
              </label>
            </div>

            <button
              type="submit"
              disabled={isAnalyzing}
              className="w-full py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-bold shadow-glow-cyan flex items-center justify-center space-x-2 transition-all"
            >
              {isAnalyzing ? (
                <>
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Analyzing Network Flow...</span>
                </>
              ) : (
                <>
                  <Zap className="w-4 h-4" />
                  <span>Execute ML Flow Analysis</span>
                </>
              )}
            </button>
          </form>
        </div>

        {/* Results Column */}
        <div className="lg:col-span-5 space-y-4">
          <div className="p-5 rounded-xl bg-cyber-card/90 border border-slate-800 shadow-cyber-card font-mono text-xs space-y-4 min-h-[300px]">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center space-x-2 border-b border-slate-800 pb-3">
              <Cpu className="w-4 h-4 text-cyan-400" />
              <span>Inference & Mitigation Outcome</span>
            </h2>

            {error && (
              <div className="p-3 rounded-lg bg-red-950 border border-red-500 text-red-200">
                {error}
              </div>
            )}

            {!result && !error && (
              <div className="py-16 text-center text-slate-500">
                <Crosshair className="w-12 h-12 text-slate-700 mx-auto mb-2 opacity-50" />
                <span>Configure flow attributes and click Execute to test ML pipeline.</span>
              </div>
            )}

            {result && (
              <div className="space-y-4">
                {/* Result Pill */}
                <div className={`p-4 rounded-xl border flex items-center justify-between ${
                  result.is_attack 
                    ? 'bg-red-950/40 border-red-500/50' 
                    : 'bg-emerald-950/40 border-emerald-500/50'
                }`}>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase font-bold">Classification</span>
                    <div className={`text-xl font-bold mt-0.5 ${
                      result.is_attack ? 'text-red-400' : 'text-emerald-400'
                    }`}>
                      {result.prediction}
                    </div>
                  </div>
                  <div className="text-right">
                    <span className="text-[10px] text-slate-400 uppercase font-bold">Confidence</span>
                    <div className="text-xl font-bold text-white mt-0.5">
                      {(result.confidence * 100).toFixed(1)}%
                    </div>
                  </div>
                </div>

                {/* Reason */}
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-slate-300">
                  <span className="text-[10px] text-slate-500 block uppercase">Inference Reasoning</span>
                  <p className="mt-1">{result.reason}</p>
                </div>

                {/* Action Taken */}
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex items-center justify-between">
                  <span className="text-slate-400">Security Action:</span>
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    result.action_taken === 'BLOCKED'
                      ? 'bg-red-950 text-red-300 border border-red-700'
                      : result.action_taken === 'ALERT_ONLY'
                      ? 'bg-amber-950 text-amber-300 border border-amber-700'
                      : 'bg-slate-800 text-slate-300'
                  }`}>
                    {result.action_taken}
                  </span>
                </div>

                {result.alert_id && (
                  <div className="flex justify-between text-slate-400">
                    <span>Generated Alert:</span>
                    <span className="text-white font-bold">Alert #{result.alert_id}</span>
                  </div>
                )}

                {result.command_id && (
                  <div className="flex justify-between text-slate-400">
                    <span>Queued Mitigation:</span>
                    <span className="text-cyan-400 font-bold">Command #{result.command_id}</span>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
