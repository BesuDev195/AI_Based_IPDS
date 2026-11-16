import React, { useState, useEffect } from 'react';
import { 
  AlertTriangle, 
  Search, 
  Filter, 
  CheckCircle, 
  RefreshCw, 
  ShieldAlert, 
  Check, 
  Edit3, 
  X,
  ExternalLink 
} from 'lucide-react';
import { alertsApi } from '../api';

export default function AlertsPage({ setActiveTab }) {
  const [alerts, setAlerts] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [typeFilter, setTypeFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [resolvedFilter, setResolvedFilter] = useState('unresolved'); // unresolved, resolved, all
  const [isLoading, setIsLoading] = useState(false);
  const [editingAlert, setEditingAlert] = useState(null);
  const [notes, setNotes] = useState('');

  const fetchAlerts = async () => {
    setIsLoading(true);
    try {
      const params = { page, page_size: pageSize };
      if (typeFilter) params.attack_type = typeFilter;
      if (severityFilter) params.severity = severityFilter;
      if (resolvedFilter === 'unresolved') params.is_resolved = false;
      if (resolvedFilter === 'resolved') params.is_resolved = true;

      const data = await alertsApi.getAlerts(params);
      setAlerts(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      console.error('Failed to load alerts:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
  }, [page, pageSize, typeFilter, severityFilter, resolvedFilter]);

  const handleToggleResolve = async (alert) => {
    try {
      const updated = await alertsApi.updateAlert(alert.id, {
        is_resolved: !alert.is_resolved
      });
      setAlerts(prev => prev.map(a => a.id === alert.id ? updated : a));
    } catch (err) {
      console.error('Failed to toggle alert status:', err);
    }
  };

  const handleSaveNotes = async (e) => {
    e.preventDefault();
    if (!editingAlert) return;
    try {
      const updated = await alertsApi.updateAlert(editingAlert.id, {
        description: notes
      });
      setAlerts(prev => prev.map(a => a.id === editingAlert.id ? updated : a));
      setEditingAlert(null);
    } catch (err) {
      console.error('Failed to update alert notes:', err);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <AlertTriangle className="w-6 h-6 text-red-500" />
            <span>Security Incident Alerts</span>
          </h1>
          <p className="text-xs text-slate-400 font-mono mt-1">
            Intrusions flagged by ML models requiring analyst triage and containment
          </p>
        </div>

        <button
          onClick={fetchAlerts}
          disabled={isLoading}
          className="p-2 rounded-lg bg-neutral-900 border border-neutral-700 text-neutral-300 hover:text-white flex items-center space-x-1.5 text-xs font-mono self-start sm:self-auto transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Filters Bar */}
      <div className="p-4 rounded-xl bg-neutral-900/90 border border-neutral-800 flex flex-wrap items-center gap-3 font-mono text-xs">
        {/* Status Filter */}
        <div className="flex items-center space-x-1.5">
          <span className="text-neutral-400">Resolution:</span>
          <select
            value={resolvedFilter}
            onChange={(e) => {
              setResolvedFilter(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-1.5 rounded-lg bg-neutral-950 border border-neutral-700 text-white focus:border-red-500 focus:outline-none"
          >
            <option value="unresolved">Unresolved Only</option>
            <option value="resolved">Resolved Only</option>
            <option value="all">All Alerts</option>
          </select>
        </div>

        {/* Attack Type Filter */}
        <div className="flex items-center space-x-1.5">
          <span className="text-neutral-400">Type:</span>
          <select
            value={typeFilter}
            onChange={(e) => {
              setTypeFilter(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-1.5 rounded-lg bg-neutral-950 border border-neutral-700 text-white focus:border-red-500 focus:outline-none"
          >
            <option value="">All Types</option>
            <option value="DoS">DoS</option>
          </select>
        </div>

        {/* Severity Filter */}
        <div className="flex items-center space-x-1.5">
          <span className="text-neutral-400">Severity:</span>
          <select
            value={severityFilter}
            onChange={(e) => {
              setSeverityFilter(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-1.5 rounded-lg bg-neutral-950 border border-neutral-700 text-white focus:border-red-500 focus:outline-none"
          >
            <option value="">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>

        <div className="ml-auto text-neutral-400">
          Total Alerts: <span className="text-red-400 font-bold">{total}</span>
        </div>
      </div>

      {/* Alerts Table */}
      <div className="rounded-xl bg-neutral-900/90 border border-neutral-800 shadow-md overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead className="text-[11px] text-neutral-400 uppercase bg-neutral-950 border-b border-neutral-800">
              <tr>
                <th className="py-3 px-4">Alert ID</th>
                <th className="py-3 px-4">Created At</th>
                <th className="py-3 px-4">Attack Vector</th>
                <th className="py-3 px-4">Attacker IP</th>
                <th className="py-3 px-4">Severity</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4">Mitigation</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-800/60">
              {isLoading ? (
                <tr>
                  <td colSpan="9" className="py-8 text-center text-neutral-400">
                    <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-2 text-red-500" />
                    <span>Loading security incident alerts...</span>
                  </td>
                </tr>
              ) : alerts.length === 0 ? (
                <tr>
                  <td colSpan="9" className="py-8 text-center text-neutral-400">
                    No incident alerts found matching criteria.
                  </td>
                </tr>
              ) : (
                alerts.map((alert) => (
                  <tr key={alert.id} className="hover:bg-neutral-800/40 transition-colors">
                    <td className="py-3.5 px-4 font-bold text-neutral-400">#{alert.id}</td>
                    <td className="py-3.5 px-4 text-neutral-400 whitespace-nowrap">
                      {new Date(alert.created_at).toLocaleString()}
                    </td>
                    <td className="py-3.5 px-4 font-bold text-red-400">{alert.attack_type}</td>
                    <td className="py-3.5 px-4 font-semibold text-neutral-200">
                      {alert.source_ip}
                    </td>
                    <td className="py-3.5 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        alert.severity === 'CRITICAL' || alert.severity === 'HIGH'
                          ? 'bg-red-950 text-red-400 border border-red-800'
                          : 'bg-amber-950 text-amber-400 border border-amber-800'
                      }`}>
                        {alert.severity}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-neutral-300">
                      {(alert.confidence * 100).toFixed(1)}%
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-neutral-800 text-neutral-300">
                        {alert.action_taken}
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        alert.is_resolved 
                          ? 'bg-neutral-800 text-neutral-300 border border-neutral-700' 
                          : 'bg-red-950 text-red-400 border border-red-800'
                      }`}>
                        {alert.is_resolved ? 'RESOLVED' : 'ACTIVE'}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-right space-x-2">
                      <button
                        onClick={() => {
                          setEditingAlert(alert);
                          setNotes(alert.description || '');
                        }}
                        className="p-1.5 rounded bg-neutral-800 hover:bg-neutral-700 text-neutral-300 hover:text-white transition-colors"
                        title="Edit Analyst Notes"
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => handleToggleResolve(alert)}
                        className={`px-2.5 py-1 rounded text-[11px] font-bold transition-colors ${
                          alert.is_resolved
                            ? 'bg-neutral-800 text-neutral-400 hover:text-white'
                            : 'bg-neutral-800 hover:bg-neutral-700 text-white border border-neutral-700'
                        }`}
                      >
                        {alert.is_resolved ? 'Reopen' : 'Resolve'}
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit Notes Modal */}
      {editingAlert && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-md bg-neutral-900 border border-neutral-700 rounded-2xl shadow-2xl p-6 font-mono text-xs space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-neutral-800">
              <h3 className="text-sm font-bold text-white uppercase">
                Analyst Incident Notes (Alert #{editingAlert.id})
              </h3>
              <button onClick={() => setEditingAlert(null)} className="text-neutral-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleSaveNotes} className="space-y-4">
              <textarea
                rows="4"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Enter investigation details, mitigation notes, or false-positive analysis..."
                className="w-full p-3 rounded-lg bg-neutral-950 border border-neutral-700 text-white placeholder-neutral-500 focus:border-red-500 focus:outline-none"
              />
              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setEditingAlert(null)}
                  className="px-4 py-2 rounded-lg bg-neutral-800 text-neutral-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 text-white font-bold shadow-md shadow-red-950/40 transition-all"
                >
                  Save Notes
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
