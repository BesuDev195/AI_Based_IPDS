import React from 'react';
import { 
  LayoutDashboard, 
  Network, 
  AlertTriangle, 
  ShieldCheck, 
  Server, 
  FileText, 
  Crosshair,
  Terminal
} from 'lucide-react';

export default function Sidebar({ activeTab, setActiveTab }) {
  const navItems = [
    { id: 'dashboard', label: 'SOC Dashboard', icon: LayoutDashboard },
    { id: 'logs', label: 'Traffic Flows', icon: Network },
    { id: 'alerts', label: 'Incident Alerts', icon: AlertTriangle, badge: true },
    { id: 'prevention', label: 'Firewall Mitigation', icon: ShieldCheck },
    { id: 'agents', label: 'Target Agents', icon: Server },
    { id: 'test', label: 'Flow Inspector', icon: Crosshair },
  ];

  return (
    <aside className="w-64 border-r border-slate-800/80 bg-cyber-dark/80 backdrop-blur-md flex flex-col justify-between p-4 hidden md:flex">
      <div className="space-y-6">
        <div>
          <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider px-3 font-mono">
            Navigation
          </span>
          <nav className="mt-2 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-cyan-950/50 text-cyan-300 border border-cyan-500/30 shadow-glow-cyan'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/60'
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <Icon className={`w-4 h-4 ${isActive ? 'text-cyan-400' : 'text-slate-400'}`} />
                    <span>{item.label}</span>
                  </div>
                  {isActive && (
                    <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 shadow-glow-cyan" />
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Threat Level Indicator */}
        <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-900/50">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-slate-400">DEFENSE POSTURE</span>
            <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-emerald-950/80 text-emerald-400 border border-emerald-800/50">
              ACTIVE
            </span>
          </div>
          <p className="text-xs text-slate-300 mt-2">
            Auto-Mitigation: <span className="text-cyan-400 font-mono font-medium">Enabled</span>
          </p>
          <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
            <div className="bg-gradient-to-r from-emerald-500 via-cyan-500 to-indigo-500 h-full w-full animate-pulse" />
          </div>
        </div>
      </div>

      {/* Footer System Spec */}
      <div className="p-3 rounded-lg bg-slate-950/80 border border-slate-800 text-[11px] font-mono text-slate-500 space-y-1">
        <div className="flex justify-between">
          <span>Engine:</span>
          <span className="text-slate-300">FastAPI ML 2.0</span>
        </div>
        <div className="flex justify-between">
          <span>Firewall:</span>
          <span className="text-slate-300">Linux iptables</span>
        </div>
        <div className="flex justify-between">
          <span>Database:</span>
          <span className="text-cyan-400">Supabase PG</span>
        </div>
      </div>
    </aside>
  );
}
