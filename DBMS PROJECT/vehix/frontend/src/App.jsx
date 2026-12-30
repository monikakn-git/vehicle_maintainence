import React, { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import CommandPalette from './components/CommandPalette';
import LoginView from './views/LoginView';

// Views
import DashboardView from './views/DashboardView';
import VehiclesView from './views/VehiclesView';
import OwnersView from './views/OwnersView';
import PredictionsView from './views/PredictionsView';
import ServiceRecordsView from './views/ServiceRecordsView';
import MaintenanceView from './views/MaintenanceView';
import InventoryView from './views/InventoryView';
import OperationsView from './views/OperationsView';
import TelemetryView from './views/TelemetryView';
import DocumentsView from './views/DocumentsView';
import AlertsView from './views/AlertsView';
import ReportsView from './views/ReportsView';
import UsersView from './views/UsersView';
import AuditView from './views/AuditView';
import SettingsView from './views/SettingsView';
import PredictiveAIView from './views/PredictiveAIView';
import VehicleAnalyticsView from './views/VehicleAnalyticsView';

class AppErrorBoundary extends React.Component {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    console.error('VEHIX encountered a rendering error.', error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <main className="app-error" role="alert">
          <div>
            <h1>VEHIX could not load this screen</h1>
            <p>Reload the app to restore your session and try again.</p>
            <button type="button" onClick={() => window.location.reload()}>
              Reload app
            </button>
          </div>
        </main>
      );
    }

    return this.props.children;
  }
}

function AppLayout() {
  const [activeView, setActiveView] = useState('dashboard');
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [navigationOpen, setNavigationOpen] = useState(false);
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);

  // Global Ctrl+K / Cmd+K listener
  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCommandPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const handleRefresh = () => {
    setRefreshTrigger((prev) => prev + 1);
  };

  const renderView = () => {
    switch (activeView) {
      case 'dashboard':
        return <DashboardView onSelectView={setActiveView} onRefreshData={handleRefresh} key={refreshTrigger} />;
      case 'vehicles':
        return <VehiclesView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'owners':
        return <OwnersView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'predictions':
        return <PredictionsView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'predictive-ai':
        return <PredictiveAIView key={refreshTrigger} />;
      case 'services':
        return <ServiceRecordsView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'maintenance':
        return <MaintenanceView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'inventory':
        return <InventoryView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'operations':
        return <OperationsView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'telemetry':
        return <TelemetryView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'documents':
        return <DocumentsView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'alerts':
        return <AlertsView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'reports':
        return <ReportsView onSelectView={setActiveView} key={refreshTrigger} />;
      case 'vehicle-analytics':
        return <VehicleAnalyticsView key={refreshTrigger} />;
      case 'users':
        return <UsersView key={refreshTrigger} />;
      case 'audit':
        return <AuditView key={refreshTrigger} />;
      case 'settings':
        return <SettingsView key={refreshTrigger} />;
      default:
        return <DashboardView onSelectView={setActiveView} onRefreshData={handleRefresh} key={refreshTrigger} />;
    }
  };

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <Sidebar
        activeView={activeView}
        onSelectView={setActiveView}
        isOpen={navigationOpen}
        onClose={() => setNavigationOpen(false)}
      />

      {/* Main Content Area */}
      <div className="main-content">
        <Header
          onSelectView={setActiveView}
          onRefreshData={handleRefresh}
          onToggleNavigation={() => setNavigationOpen((open) => !open)}
          onOpenCommandPalette={() => setCommandPaletteOpen(true)}
        />
        {renderView()}
      </div>

      {/* Global Command Palette */}
      <CommandPalette
        isOpen={commandPaletteOpen}
        onClose={() => setCommandPaletteOpen(false)}
        onSelectView={setActiveView}
      />
    </div>
  );
}

function AuthenticatedApp() {
  const { user, loading } = useAuth();

  if (loading) {
    return <main className="auth-loading" aria-live="polite">Verifying session...</main>;
  }

  return user ? <AppLayout /> : <LoginView />;
}

export default function App() {
  return (
    <AppErrorBoundary>
      <AuthProvider>
        <AuthenticatedApp />
      </AuthProvider>
    </AppErrorBoundary>
  );
}
