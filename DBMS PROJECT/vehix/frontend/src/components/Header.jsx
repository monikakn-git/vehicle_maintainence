import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../api';
import { Bell, CheckCheck, LogOut, Menu, Search, Sun, Moon } from 'lucide-react';

export default function Header({
  onSelectView,
  onRefreshData,
  onToggleNavigation,
  onOpenCommandPalette
}) {
  const { user, logout } = useAuth();
  const [unreadCount, setUnreadCount] = useState(0);
  const [criticalCount, setCriticalCount] = useState(0);
  const [recentAlerts, setRecentAlerts] = useState([]);
  const [showAlertsDropdown, setShowAlertsDropdown] = useState(false);
  const [theme, setTheme] = useState(() => localStorage.getItem('vehix_theme') || 'light');

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('vehix_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  useEffect(() => {
    loadAlertCounts();
    const interval = setInterval(loadAlertCounts, 15000);
    return () => clearInterval(interval);
  }, [user]);

  const loadAlertCounts = async () => {
    try {
      const res = await api.getUnreadAlertsCount();
      setUnreadCount(res.unread_count || 0);
      setCriticalCount(res.critical_count || 0);

      const alertsRes = await api.getAlerts({ per_page: 5, is_read: 'false' });
      setRecentAlerts(alertsRes.alerts || []);
    } catch (err) {
      // silent fail in polling
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await api.markAllAlertsRead();
      setUnreadCount(0);
      setCriticalCount(0);
      setRecentAlerts([]);
      setShowAlertsDropdown(false);
      if (onRefreshData) onRefreshData();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <header
      className="app-header glass-panel"
      style={{
        height: 'var(--header-height)',
        padding: '0 28px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        position: 'sticky',
        top: 0,
        zIndex: 100,
        borderRadius: 0,
        borderTop: 'none',
        borderLeft: 'none',
        borderRight: 'none',
        borderBottom: '1px solid var(--border-subtle)',
        background: 'var(--header-bg)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <button
          className="header-menu-toggle"
          onClick={onToggleNavigation}
          aria-label="Open navigation menu"
          style={{
            background: 'var(--bg-surface-elevated)',
            border: '1px solid var(--border-subtle)',
            color: 'var(--text-main)',
            padding: '6px',
            borderRadius: 'var(--radius-sm)',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
          }}
        >
          <Menu size={18} />
        </button>

        {/* Global Search / Command Palette Trigger Button */}
        <button
          onClick={onOpenCommandPalette}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            background: 'var(--bg-surface-elevated)',
            border: '1px solid var(--border-subtle)',
            borderRadius: 'var(--radius-sm)',
            padding: '6px 14px',
            color: 'var(--text-dim)',
            cursor: 'pointer',
            fontSize: '0.825rem',
            fontFamily: 'inherit',
            transition: 'border-color var(--transition-fast)',
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.borderColor = 'var(--accent)';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.borderColor = 'var(--border-subtle)';
          }}
        >
          <Search size={15} color="var(--accent)" />
          <span style={{ color: 'var(--text-muted)' }}>Quick navigation or search...</span>
          <kbd
            style={{
              fontSize: '0.65rem',
              padding: '1px 6px',
              background: 'var(--bg-dark)',
              border: '1px solid var(--border-subtle)',
              borderRadius: '3px',
              color: 'var(--text-dim)',
              fontWeight: 700,
            }}
          >
            Ctrl+K
          </kbd>
        </button>
      </div>

      {/* Right Utility Bar: Notifications + User Badge + Sign Out */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        {/* Notifications Bell Dropdown */}
        <div style={{ position: 'relative' }}>
          <button
            onClick={() => setShowAlertsDropdown(!showAlertsDropdown)}
            aria-label={`Notifications${unreadCount ? `, ${unreadCount} unread` : ''}`}
            aria-expanded={showAlertsDropdown}
            title="Notifications"
            style={{
              position: 'relative',
              background: 'var(--bg-surface-elevated)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-sm)',
              width: '36px',
              height: '36px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              color: unreadCount > 0 ? 'var(--accent)' : 'var(--text-dim)',
              transition: 'all 0.2s ease',
            }}
          >
            <Bell size={17} />
            {unreadCount > 0 && (
              <span
                style={{
                  position: 'absolute',
                  top: '-4px',
                  right: '-4px',
                  background: criticalCount > 0 ? 'var(--crimson)' : 'var(--amber)',
                  color: '#FFFFFF',
                  fontSize: '0.65rem',
                  fontWeight: 800,
                  width: '18px',
                  height: '18px',
                  borderRadius: '50%',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                {unreadCount}
              </span>
            )}
          </button>

          {/* Alerts Flyout Dropdown */}
          {showAlertsDropdown && (
            <div
              className="glass-panel alerts-dropdown"
              style={{
                position: 'absolute',
                right: 0,
                top: '44px',
                width: '360px',
                background: 'var(--bg-card)',
                border: '1px solid var(--border-medium)',
                borderRadius: 'var(--radius-lg)',
                boxShadow: '0 20px 40px rgba(0,0,0,0.85), 0 0 20px var(--accent-glow)',
                padding: '16px',
                zIndex: 200,
              }}
            >
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  marginBottom: '12px',
                }}
              >
                <span
                  style={{
                    fontWeight: 750,
                    fontSize: '0.85rem',
                    color: 'var(--text-main)',
                    textTransform: 'uppercase',
                    letterSpacing: '0.04em',
                  }}
                >
                  Live Alerts ({unreadCount})
                </span>
                <div style={{ display: 'flex', gap: '8px' }}>
                  {unreadCount > 0 && (
                    <button
                      onClick={handleMarkAllRead}
                      className="btn btn-secondary btn-sm"
                      style={{ fontSize: '0.7rem', padding: '2px 6px' }}
                    >
                      <CheckCheck size={11} /> Read all
                    </button>
                  )}
                  <button
                    onClick={() => {
                      setShowAlertsDropdown(false);
                      onSelectView('alerts');
                    }}
                    className="btn btn-sm"
                    style={{
                      fontSize: '0.7rem',
                      padding: '2px 6px',
                      background: 'var(--accent-soft)',
                      color: 'var(--accent)',
                    }}
                  >
                    View Center
                  </button>
                </div>
              </div>

              <div
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '8px',
                  maxHeight: '300px',
                  overflowY: 'auto',
                }}
              >
                {recentAlerts.length === 0 ? (
                  <div
                    style={{
                      padding: '24px 12px',
                      textAlign: 'center',
                      color: 'var(--text-dim)',
                      fontSize: '0.825rem',
                    }}
                  >
                    No active unread alerts
                  </div>
                ) : (
                  recentAlerts.map((alert) => (
                    <div
                      key={alert.id}
                      style={{
                        padding: '10px 12px',
                        background: 'var(--bg-surface-elevated)',
                        borderLeft: `3px solid ${
                          alert.severity === 'CRITICAL'
                            ? 'var(--crimson)'
                            : alert.severity === 'WARNING'
                            ? 'var(--amber)'
                            : 'var(--accent)'
                        }`,
                        borderRadius: 'var(--radius-sm)',
                        cursor: 'pointer',
                      }}
                      onClick={() => {
                        setShowAlertsDropdown(false);
                        onSelectView('alerts');
                      }}
                    >
                      <div
                        style={{
                          fontSize: '0.8rem',
                          fontWeight: 650,
                          color: 'var(--text-main)',
                          marginBottom: '3px',
                        }}
                      >
                        {alert.title}
                      </div>
                      <div
                        style={{
                          fontSize: '0.725rem',
                          color: 'var(--text-muted)',
                          lineHeight: 1.3,
                        }}
                      >
                        {alert.message.slice(0, 85)}...
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* Theme Toggle Button (Light/Dark Mode) */}
        <button
          onClick={toggleTheme}
          aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
          title={`Switch to ${theme === 'light' ? 'Dark' : 'Light'} theme`}
          style={{
            background: 'var(--bg-surface-elevated)',
            border: '1px solid var(--border-subtle)',
            borderRadius: 'var(--radius-sm)',
            width: '36px',
            height: '36px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: 'pointer',
            color: 'var(--text-main)',
            transition: 'all 0.2s ease',
          }}
        >
          {theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}
        </button>

        {/* User Identity Chip */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            padding: '5px 12px',
            background: 'var(--bg-surface-elevated)',
            border: '1px solid var(--border-subtle)',
            borderRadius: 'var(--radius-sm)',
          }}
        >
          <div
            style={{
              width: '26px',
              height: '26px',
              borderRadius: '4px',
              background: 'var(--accent)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#FFFFFF',
              fontWeight: 800,
              fontSize: '0.75rem',
            }}
          >
            {user?.full_name ? user.full_name[0] : 'U'}
          </div>
          <div style={{ textAlign: 'left' }}>
            <div
              style={{
                fontSize: '0.8rem',
                fontWeight: 650,
                color: 'var(--text-main)',
                lineHeight: 1.1,
              }}
            >
              {user?.full_name || 'Operator'}
            </div>
            <div
              style={{
                fontSize: '0.65rem',
                color: 'var(--accent)',
                fontWeight: 700,
                letterSpacing: '0.04em',
              }}
            >
              {user?.role}
            </div>
          </div>
        </div>

        {/* Sign Out Button */}
        <button
          className="btn btn-secondary btn-sm"
          onClick={logout}
          aria-label="Sign out"
          title="Sign out of VEHIX"
          style={{
            background: 'transparent',
            borderColor: 'var(--border-subtle)',
            color: 'var(--text-muted)',
          }}
        >
          <LogOut size={14} />
          <span>Exit</span>
        </button>
      </div>
    </header>
  );
}
