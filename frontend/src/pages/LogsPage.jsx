import React, { useState, useEffect } from 'react';
import { 
  Network, 
  Search, 
  Filter, 
  RefreshCw, 
  ChevronLeft, 
  ChevronRight, 
  Eye, 
  ShieldAlert, 
  CheckCircle2 
} from 'lucide-react';
import { detectionApi } from '../api';
import LogDetailModal from '../components/LogDetailModal';

export default function LogsPage({ refreshKey }) {
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [sourceIpFilter, setSourceIpFilter] = useState('');
  const [attackFilter, setAttackFilter] = useState('ALL'); // ALL, ATTACK, BENIGN
  const [isLoading, setIsLoading] = useState(false);
  const [selectedLog, setSelectedLog] = useState(null);

  const fetchLogs = async () => {
    setIsLoading(true);
    try {
      const params = {
        page,
        page_size: pageSize,
      };
      if (sourceIpFilter.trim()) {
        params.source_ip = sourceIpFilter.trim();
      }
      if (attackFilter === 'ATTACK') {
        params.is_attack = true;
      } else if (attackFilter === 'BENIGN') {
        params.is_attack = false;
      }

      const data = await detectionApi.getLogs(params);
      setLogs(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      console.error('Failed to load logs:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [page, pageSize, attackFilter, refreshKey]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    fetchLogs();
  };

  const totalPages = Math.ceil(total / pageSize) || 1;

  return (
    <div className="space-y-6 pb-12">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <Network className="w-6 h-6 text-blue-400" />
            <span>Network Traffic Flow Telemetry</span>
          </h1>
          <p className="text-xs text-slate-400 font-mono mt-1">
            Real-time audit log of inspected ingress and egress network flows
          </p>
        </div>

        <button
          onClick={fetchLogs}
          disabled={isLoading}
          className="p-2 rounded-lg bg-slate-900 border border-slate-700 text-slate-300 hover:text-blue-400 flex items-center space-x-1.5 text-xs font-mono self-start sm:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Filters Bar */}
      <div className="p-4 rounded-xl bg-slate-900/90 border border-slate-800 flex flex-col md:flex-row items-center justify-between gap-4 font-mono text-xs">
        {/* Search IP Form */}
        <form onSubmit={handleSearchSubmit} className="flex items-center space-x-2 w-full md:w-auto">
          <div className="relative flex-1 sm:w-64">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search Source IP..."
              value={sourceIpFilter}
              onChange={(e) => setSourceIpFilter(e.target.value)}
              className="w-full pl-9 pr-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            className="px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-semibold"
          >
            Filter
          </button>
        </form>

        {/* Attack Status Filters */}
        <div className="flex items-center space-x-2 w-full md:w-auto justify-end">
          <span className="text-slate-400 hidden sm:inline">Status:</span>
          {['ALL', 'ATTACK', 'BENIGN'].map((mode) => (
            <button
              key={mode}
              onClick={() => {
                setAttackFilter(mode);
                setPage(1);
              }}
              className={`px-3 py-1.5 rounded-lg border transition-all ${
                attackFilter === mode
                  ? 'bg-blue-950 border-blue-500 text-blue-300 font-bold shadow-sm'
                  : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-white'
              }`}
            >
              {mode}
            </button>
          ))}
        </div>
      </div>

      {/* Traffic Table */}
      <div className="rounded-xl bg-slate-900/90 border border-slate-800 shadow-md overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead className="text-[11px] text-slate-400 uppercase bg-slate-950/80 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4">Source IP : Port</th>
                <th className="py-3 px-4">Destination IP : Port</th>
                <th className="py-3 px-4">Proto</th>
                <th className="py-3 px-4">Packets / Bytes</th>
                <th className="py-3 px-4">Flags</th>
                <th className="py-3 px-4">ML Prediction</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4 text-right">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {isLoading ? (
                <tr>
                  <td colSpan="9" className="py-8 text-center text-slate-400">
                    <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-2 text-blue-400" />
                    <span>Loading network traffic telemetry...</span>
                  </td>
                </tr>
              ) : logs.length === 0 ? (
                <tr>
                  <td colSpan="9" className="py-8 text-center text-slate-400">
                    No network flow records found matching criteria.
                  </td>
                </tr>
              ) : (
                logs.map((log) => (
                  <tr 
                    key={log.id} 
                    className="hover:bg-slate-900/50 transition-colors cursor-pointer"
                    onClick={() => setSelectedLog(log)}
                  >
                    <td className="py-3 px-4 text-slate-400 whitespace-nowrap">
                      {new Date(log.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                    </td>
                    <td className="py-3 px-4 font-semibold text-blue-300">
                      {log.source_ip}:{log.source_port}
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      {log.destination_ip}:{log.destination_port}
                    </td>
                    <td className="py-3 px-4">
                      <span className="px-1.5 py-0.5 rounded bg-slate-900 text-slate-300 border border-slate-800">
                        {log.protocol}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      {log.packet_count} / {log.byte_count} B
                    </td>
                    <td className="py-3 px-4 text-amber-400 font-bold">
                      {log.tcp_flags || '-'}
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                        log.is_attack 
                          ? 'bg-red-950 text-red-400 border border-red-800' 
                          : 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                      }`}>
                        {log.prediction}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      {log.confidence ? `${(log.confidence * 100).toFixed(1)}%` : '-'}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedLog(log);
                        }}
                        className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-blue-400 transition-colors"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        <div className="px-4 py-3 border-t border-slate-800 bg-slate-950/60 flex items-center justify-between text-xs font-mono">
          <span className="text-slate-400">
            Showing Page <span className="text-white font-bold">{page}</span> of{' '}
            <span className="text-white font-bold">{totalPages}</span> ({total} Total Flows)
          </span>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 disabled:opacity-30 hover:bg-slate-800"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages}
              className="p-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 disabled:opacity-30 hover:bg-slate-800"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Log Deep Inspection Modal */}
      {selectedLog && (
        <LogDetailModal 
          log={selectedLog} 
          onClose={() => setSelectedLog(null)} 
        />
      )}
    </div>
  );
}
