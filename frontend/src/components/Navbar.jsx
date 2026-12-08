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
import redCloudImg from '../assets/redcloud.png';

export default function Navbar({ onRefresh, autoPoll, setAutoPoll }) {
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
    <header className="h-16 border-b border-neutral-800 bg-cyber-dark/95 backdrop-blur-md sticky top-0 z-30 flex items-center justify-between px-4 lg:px-6">
      {/* Brand & SOC Identity */}
      <div className="flex items-center space-x-3">
        <div className="relative flex items-center justify-center w-10 h-10 rounded-lg bg-red-950/40 border border-red-500/40 shadow-sm shadow-red-950/40 overflow-hidden p-1">
          <img src={redCloudImg} alt="Red Cloud Logo" className="w-full h-full object-contain" />
        </div>
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-lg font-bold tracking-wider text-white font-mono">
              Red Cloud - NIPDS
            </span>

          </div>
          <p className="text-[11px] text-neutral-400 font-mono hidden sm:block">
            Intrusion Detection & Autonomous Prevention
          </p>
        </div>
      </div>

      {/* Action Controls & User Profile */}
      <div className="flex items-center space-x-3">
        {/* Auto-poll Toggle */}
        <button
          onClick={() => setAutoPoll(!autoPoll)}
          className={`flex items-center space-x-1 px-2.5 py-1 text-xs rounded-md border font-mono transition-colors ${
            autoPoll 
              ? 'bg-red-950/50 border-red-500/50 text-white shadow-sm shadow-red-950/40' 
              : 'bg-neutral-900 border-neutral-800 text-neutral-400 hover:text-white'
          }`}
          title="Auto-refresh telemetry every 5 seconds"
        >
          <Radio className={`w-3.5 h-3.5 ${autoPoll ? 'text-red-500 animate-pulse' : 'text-neutral-500'}`} />
          <span className="hidden sm:inline">LIVE</span>
        </button>

        {/* Manual Refresh */}
        <button
          onClick={onRefresh}
          className="p-1.5 rounded-md bg-neutral-900 border border-neutral-800 text-neutral-300 hover:text-white hover:border-neutral-700 transition-colors"
          title="Refresh All Data"
        >
          <RefreshCw className="w-4 h-4" />
        </button>

        {/* User Info & Logout */}
        <div className="flex items-center space-x-2 pl-2 border-l border-neutral-800">
          <div className="hidden lg:block text-right">
            <div className="text-xs font-semibold text-white font-mono">{user?.username}</div>
            <div className="text-[10px] text-red-400 font-mono font-semibold">{user?.role}</div>
          </div>
          <button
            onClick={logout}
            className="p-1.5 rounded-md bg-neutral-900 border border-neutral-800 text-neutral-400 hover:text-red-400 hover:border-red-800 transition-colors"
            title="Logout Session"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
}
