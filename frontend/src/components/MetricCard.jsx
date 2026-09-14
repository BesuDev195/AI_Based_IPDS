import React from 'react';

export default function MetricCard({ 
  title, 
  value, 
  subtitle, 
  icon: Icon, 
  variant = 'cyan',
  badge,
  onClick
}) {
  const variantStyles = {
    cyan: {
      border: 'border-cyan-500/20 hover:border-cyan-500/50',
      iconBg: 'bg-cyan-950/60 text-cyan-400 border-cyan-500/40',
      valueColor: 'text-white',
      glow: 'hover:shadow-glow-cyan',
    },
    red: {
      border: 'border-red-500/20 hover:border-red-500/50',
      iconBg: 'bg-red-950/60 text-red-400 border-red-500/40',
      valueColor: 'text-red-400',
      glow: 'hover:shadow-glow-red',
    },
    amber: {
      border: 'border-amber-500/20 hover:border-amber-500/50',
      iconBg: 'bg-amber-950/60 text-amber-400 border-amber-500/40',
      valueColor: 'text-amber-400',
      glow: 'hover:shadow-lg hover:shadow-amber-500/20',
    },
    emerald: {
      border: 'border-emerald-500/20 hover:border-emerald-500/50',
      iconBg: 'bg-emerald-950/60 text-emerald-400 border-emerald-500/40',
      valueColor: 'text-emerald-400',
      glow: 'hover:shadow-lg hover:shadow-emerald-500/20',
    },
    indigo: {
      border: 'border-indigo-500/20 hover:border-indigo-500/50',
      iconBg: 'bg-indigo-950/60 text-indigo-400 border-indigo-500/40',
      valueColor: 'text-indigo-300',
      glow: 'hover:shadow-glow-blue',
    },
  };

  const style = variantStyles[variant] || variantStyles.cyan;

  return (
    <div 
      onClick={onClick}
      className={`p-4 rounded-xl bg-cyber-card/90 backdrop-blur-md border ${style.border} ${style.glow} shadow-cyber-card transition-all duration-300 cursor-pointer group`}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-mono text-slate-400 font-medium tracking-wide uppercase">
            {title}
          </p>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className={`text-2xl lg:text-3xl font-bold font-mono tracking-tight ${style.valueColor}`}>
              {value}
            </span>
            {badge && (
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
                {badge}
              </span>
            )}
          </div>
        </div>

        {Icon && (
          <div className={`p-2.5 rounded-lg border ${style.iconBg} transition-transform group-hover:scale-110`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>

      {subtitle && (
        <p className="mt-3 text-xs text-slate-400 font-mono flex items-center space-x-1.5 border-t border-slate-800/80 pt-2.5">
          <span>{subtitle}</span>
        </p>
      )}
    </div>
  );
}
