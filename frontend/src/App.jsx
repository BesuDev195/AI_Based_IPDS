import React, { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';

import DashboardPage from './pages/DashboardPage';
import LogsPage from './pages/LogsPage';
import AlertsPage from './pages/AlertsPage';
import PreventionPage from './pages/PreventionPage';
import AgentsPage from './pages/AgentsPage';
import FlowInspectorPage from './pages/FlowInspectorPage';
import LoginPage from './pages/LoginPage';
import ProfilePage from './pages/ProfilePage';

function MainApp() {
  const { isAuthenticated, isLoading } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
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
      <div className="min-h-screen bg-cyber-dark flex flex-col items-center justify-center space-y-4 font-mono text-red-500">
        <div className="w-12 h-12 border-4 border-red-500/20 border-t-red-500 rounded-full animate-spin shadow-lg shadow-red-950/50" />
        <span className="text-sm tracking-wider text-neutral-300 font-semibold">INITIALIZING RED CLOUD - NIPDS TELEMETRY...</span>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <LoginPage />;
  }

  return (
    <div className="min-h-screen bg-cyber-dark text-neutral-100 flex flex-col font-sans">
      {/* Top Navbar */}
      <Navbar
        onRefresh={handleRefresh}
        autoPoll={autoPoll}
        setAutoPoll={setAutoPoll}
      />

      {/* Main Layout Area */}
      <div className="flex-1 flex overflow-hidden">
        {/* Nav Sidebar */}
        <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

        {/* Dynamic Page Workspace */}
        <main className="flex-1 overflow-y-auto p-4 lg:p-6 ">
          <div className="max-w-7xl mx-auto">
            {activeTab === 'dashboard' && (
              <DashboardPage 
                refreshKey={refreshKey}
                setActiveTab={setActiveTab}
              />
            )}
            {activeTab === 'logs' && (
              <LogsPage refreshKey={refreshKey} />
            )}
            {activeTab === 'alerts' && (
              <AlertsPage refreshKey={refreshKey} setActiveTab={setActiveTab} />
            )}
            {activeTab === 'prevention' && (
              <PreventionPage refreshKey={refreshKey} />
            )}
            {activeTab === 'agents' && (
              <AgentsPage refreshKey={refreshKey} />
            )}
            {activeTab === 'test' && (
              <FlowInspectorPage />
            )}
            {activeTab === 'profile' && (
              <ProfilePage />
            )}
          </div>
        </main>
      </div>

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
