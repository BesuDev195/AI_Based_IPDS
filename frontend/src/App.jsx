import React, { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import SimulationModal from './components/SimulationModal';

import DashboardPage from './pages/DashboardPage';
import LogsPage from './pages/LogsPage';
import AlertsPage from './pages/AlertsPage';
import PreventionPage from './pages/PreventionPage';
import AgentsPage from './pages/AgentsPage';
import FlowInspectorPage from './pages/FlowInspectorPage';
import LoginPage from './pages/LoginPage';

function MainApp() {
  const { isAuthenticated, isLoading } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isSimulationOpen, setIsSimulationOpen] = useState(false);
  const [autoPoll, setAutoPoll] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);

  const handleRefresh = () => {
    setRefreshKey(k => k + 1);
  };

  useEffect(() => {
    if (!autoPoll || !isAuthenticated) return;
    const interval = setInterval(() => {
      setRefreshKey(k => k + 1);
    }, 5000);
    return () => clearInterval(interval);
  }, [autoPoll, isAuthenticated]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-cyber-dark flex flex-col items-center justify-center space-y-4 font-mono text-cyan-400">
        <div className="w-12 h-12 border-4 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin shadow-glow-cyan" />
        <span className="text-sm tracking-wider">INITIALIZING AI-NIDPS SOC TELEMETRY...</span>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <LoginPage />;
  }

  return (
    <div className="min-h-screen bg-cyber-dark text-slate-100 flex flex-col font-sans">
      {/* Top Navbar */}
      <Navbar
        onOpenSimulation={() => setIsSimulationOpen(true)}
        onRefresh={handleRefresh}
        autoPoll={autoPoll}
        setAutoPoll={setAutoPoll}
      />

      {/* Main Layout Area */}
      <div className="flex-1 flex overflow-hidden">
        {/* Nav Sidebar */}
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

        {/* Dynamic Page Workspace */}
        <main className="flex-1 overflow-y-auto p-4 lg:p-6 cyber-grid-bg">
          <div className="max-w-7xl mx-auto">
            {activeTab === 'dashboard' && (
              <DashboardPage 
                key={`dash-${refreshKey}`}
                onOpenSimulation={() => setIsSimulationOpen(true)}
                setActiveTab={setActiveTab}
              />
            )}
            {activeTab === 'logs' && (
              <LogsPage key={`logs-${refreshKey}`} />
            )}
            {activeTab === 'alerts' && (
              <AlertsPage key={`alerts-${refreshKey}`} setActiveTab={setActiveTab} />
            )}
            {activeTab === 'prevention' && (
              <PreventionPage key={`prev-${refreshKey}`} />
            )}
            {activeTab === 'agents' && (
              <AgentsPage key={`agents-${refreshKey}`} />
            )}
            {activeTab === 'test' && (
              <FlowInspectorPage />
            )}
          </div>
        </main>
      </div>

      {/* Global Quick Simulation Modal */}
      <SimulationModal
        isOpen={isSimulationOpen}
        onClose={() => setIsSimulationOpen(false)}
        onSimulationComplete={handleRefresh}
      />
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <MainApp />
    </AuthProvider>
  );
}
