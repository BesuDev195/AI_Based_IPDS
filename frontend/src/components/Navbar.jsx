import React, { useState, useEffect } from 'react';
import { 
  ShieldAlert, 
  Activity, 
  Database, 
  Cpu, 
  RefreshCw, 
  LogOut, 
  Zap, 
  Radio, 
  CheckCircle2, 
  AlertCircle 
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { statsApi } from '../api';

export default function Navbar({ onOpenSimulation, onRefresh, autoPoll, setAutoPoll }) {
  const { user, logout } = useAuth();
  const [health, setHealth] = useState(null);
  const [currentTime, setCurrentTime] = useState(new Date().toUTCString());

  const fetchHealth = async () => {
    try {
      const data = await statsApi.getHealth();
      setHealth(data);
    } catch (err) {
      setHealth({ status: 'offline' });
    }
  };

  useEffect(() => {
    fetchHealth();
    const timer = setInterval(() => {
      setCurrentTime(new Date().toUTCString());
    }, 1000);
    const healthTimer = setInterval(fetchHealth, 15000);
    return () => {
      clearInterval(timer);
      clearInterval(healthTimer);
    };
  }, []);

  const isOnline = health && health.status === 'online';
  const isFallbackML = health?.machine_learning?.is_fallback_mode;

  return (
    <header className="h-16 border-b border-slate-800/80 bg-cyber-dark/95 backdrop-blur-md sticky top-0 z-30 flex items-center justify-between px-4 lg:px-6">
      {/* Brand & SOC Identity */}
      <div className="flex items-center space-x-3">
        <div className="relative flex items-center justify-center w-10 h-10 rounded-lg bg-cyan-950/60 border border-cyan-500/40 text-cyan-400 shadow-glow-cyan">
          <ShieldAlert className="w-6 h-6 animate-pulse" />
          <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-cyan-400 rounded-full animate-ping" />
        </div>
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-lg font-bold tracking-wider text-white font-mono">
              AI-NIDPS
            </span>
            <span className="text-xs px-2 py-0.5 rounded bg-cyan-900/60 text-cyan-300 border border-cyan-700/50 font-mono">
              SOC v1.0
            </span>
          </div>
          <p className="text-[11px] text-slate-400 font-mono hidden sm:block">
            Intrusion Detection & Autonomous Prevention
          </p>
        </div>
      </div>

      {/* System Telemetry Badges */}
      <div className="hidden md:flex items-center space-x-3">
        {/* Core Status */}
        <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-slate-900/80 border border-slate-700/60 text-xs font-mono">
          <span className={`w-2 h-2 rounded-full ${isOnline ? 'bg-emerald-400 shadow-glow-cyan' : 'bg-red-500'}`} />
          <span className="text-slate-300">API:</span>
          <span className={isOnline ? 'text-emerald-400 font-semibold' : 'text-red-400 font-semibold'}>
            {isOnline ? 'LIVE' : 'OFFLINE'}
          </span>
        </div>

        {/* Database */}
        <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-slate-900/80 border border-slate-700/60 text-xs font-mono text-slate-300">
          <Database className="w-3.5 h-3.5 text-cyan-400" />
          <span>DB:</span>
          <span className="text-cyan-300 font-medium">Supabase PG</span>
        </div>

        {/* ML Engine Status */}
        <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-slate-900/80 border border-slate-700/60 text-xs font-mono text-slate-300">
          <Cpu className="w-3.5 h-3.5 text-indigo-400" />
          <span>ML:</span>
          <span className={isFallbackML ? 'text-amber-400' : 'text-indigo-400 font-medium'}>
            {isFallbackML ? 'Heuristic' : 'ML Model'}
          </span>
        </div>
      </div>

      {/* Action Controls & User Profile */}
      <div className="flex items-center space-x-3">
        {/* Auto-poll Toggle */}
        <button
          onClick={() => setAutoPoll(!autoPoll)}
          className={`flex items-center space-x-1 px-2.5 py-1 text-xs rounded-md border font-mono transition-colors ${
            autoPoll 
              ? 'bg-cyan-950/60 border-cyan-500/50 text-cyan-300 shadow-glow-cyan' 
              : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
          }`}
          title="Auto-refresh telemetry every 5 seconds"
        >
          <Radio className={`w-3.5 h-3.5 ${autoPoll ? 'text-cyan-400 animate-pulse' : ''}`} />
          <span className="hidden sm:inline">LIVE</span>
        </button>

        {/* Manual Refresh */}
        <button
          onClick={onRefresh}
          className="p-1.5 rounded-md bg-slate-900 border border-slate-800 text-slate-300 hover:text-cyan-400 hover:border-cyan-500/40 transition-colors"
          title="Refresh All Data"
        >
          <RefreshCw className="w-4 h-4" />
        </button>

        {/* Quick Attack Simulator Button */}
        <button
          onClick={onOpenSimulation}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-gradient-to-r from-red-600 to-amber-600 hover:from-red-500 hover:to-amber-500 text-white text-xs font-semibold shadow-glow-red transition-all transform hover:scale-[1.02]"
        >
          <Zap className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">Simulate Attack</span>
          <span className="sm:hidden">Attack</span>
        </button>

        {/* User Info & Logout */}
        <div className="flex items-center space-x-2 pl-2 border-l border-slate-800">
          <div className="hidden lg:block text-right">
            <div className="text-xs font-semibold text-white font-mono">{user?.username}</div>
            <div className="text-[10px] text-cyan-400 font-mono">{user?.role}</div>
          </div>
          <button
            onClick={logout}
            className="p-1.5 rounded-md bg-slate-900 border border-slate-800 text-slate-400 hover:text-red-400 hover:border-red-900 transition-colors"
            title="Logout Session"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
