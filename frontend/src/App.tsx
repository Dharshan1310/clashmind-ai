import { useState } from 'react';
import { Layout, type NavTab } from './components/Layout';
import { AuthProvider, useAuth } from './context/AuthContext';
import { AuthPage } from './pages/AuthPage';
import { DashboardPage } from './pages/DashboardPage';
import { OptimizerPage } from './pages/OptimizerPage';
import { SettingsPage } from './pages/SettingsPage';
import { StrategyPlannerPage } from './pages/StrategyPlannerPage';
import { WarHistoryPage } from './pages/WarHistoryPage';
import { WarRoomPage } from './pages/WarRoomPage';

function AppShell() {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center text-slate-400 text-sm">
        Initializing ClashMind AI...
      </div>
    );
  }

  if (!user) {
    return <AuthPage />;
  }

  return (
    <Layout activeTab={activeTab} onSelectTab={setActiveTab}>
      {activeTab === 'dashboard' && <DashboardPage />}
      {activeTab === 'optimizer' && <OptimizerPage />}
      {activeTab === 'war-room' && <WarRoomPage />}
      {activeTab === 'strategy' && <StrategyPlannerPage />}
      {activeTab === 'history' && <WarHistoryPage />}
      {activeTab === 'settings' && <SettingsPage />}
    </Layout>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  );
}
