import React from 'react';
import { 
  LayoutDashboard, 
  Network, 
  AlertTriangle, 
  ShieldCheck, 
  Server, 
  FileText, 
  Crosshair,
  Terminal,
  User
} from 'lucide-react';

export default function Sidebar({ activeTab, setActiveTab }) {
  const navItems = [
    { id: 'dashboard', label: 'SOC Dashboard', icon: LayoutDashboard },
    { id: 'logs', label: 'Traffic Flows', icon: Network },
    { id: 'alerts', label: 'Incident Alerts', icon: AlertTriangle, badge: true },
    { id: 'prevention', label: 'Firewall Mitigation', icon: ShieldCheck },
    { id: 'agents', label: 'Agent Devices', icon: Server },
    { id: 'test', label: 'Flow Inspector', icon: Crosshair },
    { id: 'profile', label: 'Profile Settings', icon: User },
  ];

  return (
    <aside className="w-64 border-r border-neutral-800 bg-cyber-dark/90 backdrop-blur-md flex flex-col justify-between p-4 hidden md:flex">
      <div className="space-y-6">
        <div>
          <span className="text-[11px] font-bold text-neutral-500 uppercase tracking-wider px-3 font-mono">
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
                      ? 'bg-red-950/40 text-white border border-red-500/40 shadow-sm shadow-red-950/40 font-semibold'
                      : 'text-neutral-400 hover:text-white hover:bg-neutral-900/60'
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <Icon className={`w-4 h-4 ${isActive ? 'text-red-500' : 'text-neutral-400'}`} />
                    <span>{item.label}</span>
                  </div>
                  {isActive && (
                    <span className="w-1.5 h-1.5 rounded-full bg-red-500 shadow-sm shadow-red-500/60" />
                  )}
                </button>
              );
            })}
          </nav>
        </div>


      </div>


    </aside>
  );
}
