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
      border: 'border-neutral-800 hover:border-red-500/50',
      iconBg: 'bg-neutral-800/80 text-white border-neutral-700',
      valueColor: 'text-white',
      glow: 'hover:shadow-md hover:shadow-red-950/30',
    },
    red: {
      border: 'border-red-500/30 hover:border-red-500/60',
      iconBg: 'bg-red-950/60 text-red-400 border-red-500/40',
      valueColor: 'text-red-400',
      glow: 'hover:shadow-lg hover:shadow-red-950/50',
    },
    amber: {
      border: 'border-neutral-800 hover:border-amber-500/50',
      iconBg: 'bg-neutral-900 text-amber-400 border-amber-500/30',
      valueColor: 'text-amber-300',
      glow: 'hover:shadow-sm',
    },
    emerald: {
      border: 'border-neutral-800 hover:border-emerald-500/50',
      iconBg: 'bg-neutral-900 text-emerald-400 border-emerald-500/30',
      valueColor: 'text-emerald-400',
      glow: 'hover:shadow-sm',
    },
    indigo: {
      border: 'border-neutral-800 hover:border-red-500/40',
      iconBg: 'bg-neutral-900 text-neutral-300 border-neutral-700',
      valueColor: 'text-white',
      glow: 'hover:shadow-sm',
    },
  };

  const style = variantStyles[variant] || variantStyles.cyan;

  return (
    <div 
      onClick={onClick}
      className={`p-4 rounded-xl bg-neutral-900/90 backdrop-blur-md border ${style.border} ${style.glow} shadow-md transition-all duration-300 cursor-pointer group`}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-mono text-neutral-400 font-medium tracking-wide uppercase">
            {title}
          </p>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className={`text-2xl lg:text-3xl font-bold font-mono tracking-tight ${style.valueColor}`}>
              {value}
            </span>
            {badge && (
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-red-950/60 text-red-300 border border-red-800/50">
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
        <p className="mt-3 text-xs text-neutral-400 font-mono flex items-center space-x-1.5 border-t border-neutral-800/80 pt-2.5">
          <span>{subtitle}</span>
        </p>
      )}
    </div>
  );
}
