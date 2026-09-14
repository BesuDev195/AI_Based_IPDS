import React from 'react';
import { 
  PieChart, 
  Pie, 
  Cell, 
  Tooltip, 
  ResponsiveContainer, 
  Legend 
} from 'recharts';

export default function AttackBreakdownChart({ breakdown = {}, totalAttacks = 0, totalBenign = 0 }) {
  // Aggregate breakdown data safely
  const dosCount = breakdown.DoS || breakdown.DOS || 0;
  const scanCount = breakdown.PortScan || breakdown.SCAN || 0;

  const data = [
    { name: 'Normal Traffic', value: totalBenign, color: '#10b981' },
    { name: 'DoS / Flood', value: dosCount, color: '#ef4444' },
    { name: 'PortScan Probe', value: scanCount, color: '#f59e0b' },
  ].filter(item => item.value > 0);

  // If no data yet, show neutral placeholder
  const chartData = data.length > 0 ? data : [
    { name: 'No Events Yet', value: 1, color: '#334155' }
  ];

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const { name, value, color } = payload[0].payload;
      return (
        <div className="p-3 bg-slate-900/95 border border-slate-700 rounded-lg shadow-xl font-mono text-xs">
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }} />
            <span className="text-white font-semibold">{name}</span>
          </div>
          <div className="mt-1 text-slate-300">
            Count: <span className="text-white font-bold">{value.toLocaleString()}</span>
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="p-5 rounded-xl bg-cyber-card/90 backdrop-blur-md border border-slate-800/80 shadow-cyber-card flex flex-col justify-between">
      <div className="flex items-center justify-between pb-3 border-b border-slate-800/80">
        <div>
          <h3 className="text-sm font-semibold text-white font-mono tracking-wide">
            INTRUSION CLASSIFICATION
          </h3>
          <p className="text-xs text-slate-400">ML Classification Breakdown</p>
        </div>
        <div className="px-2.5 py-1 rounded bg-slate-900 border border-slate-800 text-[11px] font-mono text-cyan-400">
          Total: {(totalAttacks + totalBenign).toLocaleString()}
        </div>
      </div>

      <div className="h-64 w-full relative mt-2">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Tooltip content={<CustomTooltip />} />
            <Pie
              data={chartData}
              cx="50%"
              cy="50%"
              innerRadius={55}
              outerRadius={85}
              paddingAngle={4}
              dataKey="value"
            >
              {chartData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} stroke="#0b0f19" strokeWidth={2} />
              ))}
            </Pie>
            <Legend 
              formatter={(value, entry) => (
                <span className="text-xs font-mono text-slate-300">
                  {value} ({entry.payload.value})
                </span>
              )}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>

      {/* Summary indicators */}
      <div className="grid grid-cols-3 gap-2 mt-4 pt-3 border-t border-slate-800/80 text-center font-mono">
        <div className="p-2 rounded bg-slate-950/60 border border-emerald-900/30">
          <div className="text-[10px] text-slate-400">BENIGN</div>
          <div className="text-sm font-bold text-emerald-400">{totalBenign}</div>
        </div>
        <div className="p-2 rounded bg-slate-950/60 border border-red-900/30">
          <div className="text-[10px] text-slate-400">DoS</div>
          <div className="text-sm font-bold text-red-400">{dosCount}</div>
        </div>
        <div className="p-2 rounded bg-slate-950/60 border border-amber-900/30">
          <div className="text-[10px] text-slate-400">PORTSCAN</div>
          <div className="text-sm font-bold text-amber-400">{scanCount}</div>
        </div>
      </div>
    </div>
  );
}
