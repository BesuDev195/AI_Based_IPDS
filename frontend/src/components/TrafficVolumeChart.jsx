import React from 'react';
import { 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  CartesianGrid 
} from 'recharts';

export default function TrafficVolumeChart({ recentLogs = [] }) {
  // Synthesize timeline points from recent logs or provide realistic time points
  const processLogsToTimeline = () => {
    if (!recentLogs || recentLogs.length === 0) {
      // Mock realistic baseline points for display
      return [
        { time: '10:00', normal: 24, attacks: 0 },
        { time: '10:15', normal: 45, attacks: 1 },
        { time: '10:30', normal: 80, attacks: 0 },
        { time: '10:45', normal: 120, attacks: 4 },
        { time: '11:00', normal: 95, attacks: 1 },
        { time: '11:15', normal: 160, attacks: 8 },
        { time: '11:30', normal: 210, attacks: 2 },
      ];
    }

    // Group logs into buckets
    const points = [];
    const reversed = [...recentLogs].reverse().slice(-10);
    reversed.forEach((log, idx) => {
      const date = new Date(log.created_at);
      const timeStr = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
      points.push({
        time: timeStr || `#${idx + 1}`,
        normal: log.is_attack ? 0 : 1,
        attacks: log.is_attack ? 1 : 0,
        packets: log.packet_count || 10,
        bytes: Math.round((log.byte_count || 1000) / 100),
      });
    });
    return points;
  };

  const chartData = processLogsToTimeline();

  return (
    <div className="p-5 rounded-xl bg-neutral-900/90 backdrop-blur-md border border-neutral-800 shadow-md flex flex-col justify-between">
      <div className="flex items-center justify-between pb-3 border-b border-neutral-800">
        <div>
          <h3 className="text-sm font-semibold text-white font-mono tracking-wide">
            REAL-TIME FLOW TELEMETRY
          </h3>
          <p className="text-xs text-neutral-400">Flow Packets & Malicious Activity</p>
        </div>
        <div className="flex items-center space-x-3 text-xs font-mono">
          <div className="flex items-center space-x-1.5 text-neutral-300">
            <span className="w-2.5 h-2.5 rounded-full bg-neutral-300" />
            <span>Traffic Volume</span>
          </div>
          <div className="flex items-center space-x-1.5 text-red-400">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500 shadow-sm shadow-red-500/50" />
            <span>Intrusions</span>
          </div>
        </div>
      </div>

      <div className="h-64 w-full mt-3">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="colorNormal" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#e2e8f0" stopOpacity={0.35}/>
                <stop offset="95%" stopColor="#e2e8f0" stopOpacity={0.0}/>
              </linearGradient>
              <linearGradient id="colorAttack" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#ef4444" stopOpacity={0.65}/>
                <stop offset="95%" stopColor="#ef4444" stopOpacity={0.0}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#252933" opacity={0.6} />
            <XAxis dataKey="time" stroke="#717886" fontSize={11} tickLine={false} />
            <YAxis stroke="#717886" fontSize={11} tickLine={false} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#13161c',
                borderColor: '#2e3442',
                borderRadius: '8px',
                fontFamily: 'monospace',
                fontSize: '12px',
                color: '#ffffff',
              }}
            />
            <Area 
              type="monotone" 
              dataKey="packets" 
              name="Flow Packets"
              stroke="#e2e8f0" 
              strokeWidth={2}
              fillOpacity={1} 
              fill="url(#colorNormal)" 
            />
            <Area 
              type="monotone" 
              dataKey="attacks" 
              name="Attacks Detected"
              stroke="#ef4444" 
              strokeWidth={2}
              fillOpacity={1} 
              fill="url(#colorAttack)" 
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-4 pt-3 border-t border-neutral-800 flex items-center justify-between text-xs font-mono text-neutral-400">
        <span>Dynamic Window: Last 10 Analyzed Flows</span>
        <span className="text-red-400 flex items-center space-x-1.5 font-semibold">
          <span className="w-2 h-2 rounded-full bg-red-500 animate-ping" />
          <span>Telemetry Active</span>
        </span>
      </div>
    </div>
  );
}
