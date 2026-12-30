import React from 'react';
import {
  LayoutDashboard,
  Truck,
  Users,
  Activity,
  Wrench,
  Calendar,
  Package,
  Building2,
  Gauge,
  FileText,
  Bell,
  BarChart3,
  ShieldCheck,
  UserCheck,
  Settings,
  X,
  Sparkles,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const NAV_GROUPS = [
  {
    title: 'Overview',
    items: [
      { id: 'dashboard', label: 'Command Center', icon: LayoutDashboard, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'INVENTORY_MANAGER', 'VEHICLE_OWNER'] },
    ],
  },
  {
    title: 'Fleet',
    items: [
      { id: 'vehicles', label: 'Vehicles', icon: Truck, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'VEHICLE_OWNER'] },
      { id: 'owners', label: 'Owners', icon: Users, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER'] },
      { id: 'telemetry', label: 'Usage & Workload', icon: Gauge, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER'] },
    ],
  },
  {
    title: 'Maintenance',
    items: [
      { id: 'services', label: 'Service Records', icon: Wrench, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'VEHICLE_OWNER'] },
      { id: 'maintenance', label: 'Maintenance Planner', icon: Calendar, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'VEHICLE_OWNER'] },
      { id: 'predictions', label: 'Maintenance Risk', icon: Activity, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'VEHICLE_OWNER'] },
    ],
  },
  {
    title: 'AI Tools',
    items: [
      { id: 'predictive-ai', label: 'Predictive AI', icon: Sparkles, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'INVENTORY_MANAGER', 'VEHICLE_OWNER'] },
    ],
  },
  {
    title: 'Operations',
    items: [
      { id: 'operations', label: 'Service Centers & Staff', icon: Building2, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'INVENTORY_MANAGER'] },
      { id: 'inventory', label: 'Inventory & Parts', icon: Package, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'INVENTORY_MANAGER', 'MECHANIC'] },
    ],
  },
  {
    title: 'Records',
    items: [
      { id: 'documents', label: 'Vehicle Documents', icon: FileText, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'VEHICLE_OWNER'] },
      { id: 'alerts', label: 'Alerts & Notices', icon: Bell, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'INVENTORY_MANAGER', 'VEHICLE_OWNER'] },
    ],
  },
  {
    title: 'Analytics',
    items: [
      { id: 'reports', label: 'Reports & Costs', icon: BarChart3, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'INVENTORY_MANAGER'] },
      { id: 'vehicle-analytics', label: 'Vehicle Analytics', icon: Activity, roles: ['ADMIN', 'FLEET_MANAGER', 'SERVICE_MANAGER', 'MECHANIC', 'VEHICLE_OWNER'] },
    ],
  },
  {
    title: 'Administration',
    items: [
      { id: 'users', label: 'User Management', icon: UserCheck, roles: ['ADMIN'] },
      { id: 'audit', label: 'Audit Log', icon: ShieldCheck, roles: ['ADMIN', 'FLEET_MANAGER'] },
      { id: 'settings', label: 'Settings', icon: Settings, roles: ['ADMIN', 'FLEET_MANAGER'] },
    ],
  },
];

export default function Sidebar({ activeView, onSelectView, isOpen, onClose }) {
  const { user } = useAuth();
  const userRole = user?.role || 'VEHICLE_OWNER';

  return (
    <>
      {isOpen && <button className="sidebar-scrim" onClick={onClose} aria-label="Close navigation" />}
      <aside
        className={`app-sidebar${isOpen ? ' is-open' : ''}`}
        style={{
          width: 'var(--sidebar-width)',
          height: '100vh',
          position: 'fixed',
          left: 0,
          top: 0,
          background: 'var(--sidebar-bg)',
          borderRight: '1px solid var(--sidebar-border)',
          display: 'flex',
          flexDirection: 'column',
          zIndex: 110,
        }}
      >
        {/* Brand Header */}
        <div
          style={{
            padding: '20px 22px 18px',
            borderBottom: '1px solid var(--sidebar-border)',
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            background: 'rgba(0, 0, 0, 0.15)',
          }}
        >
          <div
            style={{
              width: '38px',
              height: '38px',
              borderRadius: 'var(--radius-sm)',
              background: 'linear-gradient(135deg, #0EA5E9 0%, #0284C7 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: '0 0 16px rgba(14, 165, 233, 0.35)',
            }}
          >
            <Truck size={20} color="#FFFFFF" strokeWidth={2.2} />
          </div>
          <div style={{ flex: 1 }}>
            <div
              style={{
                fontSize: '1.2rem',
                fontWeight: 800,
                letterSpacing: '0.04em',
                color: '#FFFFFF',
                lineHeight: 1.1,
              }}
            >
              VEHIX
            </div>
          </div>
          {isOpen && (
            <button
              onClick={onClose}
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--sidebar-text)',
                cursor: 'pointer',
              }}
              aria-label="Close menu"
            >
              <X size={18} />
            </button>
          )}
        </div>

        {/* Navigation Groups */}
        <nav
          aria-label="Main navigation"
          style={{
            flex: 1,
            padding: '14px 12px',
            overflowY: 'auto',
            display: 'flex',
            flexDirection: 'column',
            gap: '16px',
          }}
        >
          {NAV_GROUPS.map((group) => {
            const permittedItems = group.items.filter((item) =>
              item.roles.includes(userRole)
            );
            if (permittedItems.length === 0) return null;

            return (
              <div key={group.title}>
                <div
                  style={{
                    fontSize: '0.65rem',
                    fontWeight: 750,
                    color: 'var(--text-dim)',
                    textTransform: 'uppercase',
                    letterSpacing: '0.08em',
                    padding: '4px 10px 6px',
                  }}
                >
                  {group.title}
                </div>
                <ul
                  style={{
                    listStyle: 'none',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '2px',
                  }}
                >
                  {permittedItems.map((item) => {
                    const Icon = item.icon;
                    const isActive = activeView === item.id;
                    return (
                      <li key={item.id}>
                        <button
                          onClick={() => {
                            onSelectView(item.id);
                            if (onClose) onClose();
                          }}
                          aria-current={isActive ? 'page' : undefined}
                          title={item.label}
                          style={{
                            width: '100%',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'space-between',
                            padding: '9px 12px',
                            borderRadius: 'var(--radius-sm)',
                            background: isActive
                              ? 'var(--sidebar-active-bg)'
                              : 'transparent',
                            color: isActive
                              ? 'var(--sidebar-text-active)'
                              : 'var(--sidebar-text)',
                            borderLeft: isActive
                              ? '3px solid var(--sidebar-active-border)'
                              : '3px solid transparent',
                            borderTop: 'none',
                            borderRight: 'none',
                            borderBottom: 'none',
                            cursor: 'pointer',
                            transition: 'all var(--transition-fast)',
                            textAlign: 'left',
                            fontFamily: 'inherit',
                          }}
                          onMouseEnter={(e) => {
                            if (!isActive) {
                              e.currentTarget.style.background =
                                'rgba(255, 255, 255, 0.05)';
                              e.currentTarget.style.color = '#FFFFFF';
                            }
                          }}
                          onMouseLeave={(e) => {
                            if (!isActive) {
                              e.currentTarget.style.background = 'transparent';
                              e.currentTarget.style.color = 'var(--sidebar-text)';
                            }
                          }}
                        >
                          <div
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: '10px',
                            }}
                          >
                            <Icon
                              size={16}
                              color={
                                isActive
                                  ? 'var(--sidebar-active-border)'
                                  : 'var(--sidebar-text)'
                              }
                              strokeWidth={isActive ? 2.4 : 1.8}
                            />
                            <span
                              style={{
                                fontSize: '0.825rem',
                                fontWeight: isActive ? 600 : 500,
                              }}
                            >
                              {item.label}
                            </span>
                          </div>
                          {item.badge && (
                            <span
                              style={{
                                fontSize: '0.62rem',
                                fontWeight: 750,
                                background: 'rgba(37, 99, 235, 0.25)',
                                color: '#93C5FD',
                                border: '1px solid rgba(147, 197, 253, 0.3)',
                                padding: '1px 5px',
                                borderRadius: '3px',
                                letterSpacing: '0.04em',
                              }}
                            >
                              {item.badge}
                            </span>
                          )}
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
        </nav>

        {/* User Role Identity Badge */}
        <div
          style={{
            padding: '14px 18px',
            borderTop: '1px solid var(--sidebar-border)',
            background: 'rgba(0, 0, 0, 0.15)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <div>
            <div
              style={{
                fontSize: '0.78rem',
                fontWeight: 650,
                color: '#FFFFFF',
                lineHeight: 1.2,
              }}
            >
              {user?.full_name || 'System Operator'}
            </div>
            <div
              style={{
                fontSize: '0.68rem',
                color: 'var(--sidebar-active-border)',
                fontWeight: 700,
                letterSpacing: '0.04em',
              }}
            >
              {userRole}
            </div>
          </div>
          <span
            style={{
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              background: '#10B981',
            }}
            title="System Connected"
          />
        </div>
      </aside>
    </>
  );
}
