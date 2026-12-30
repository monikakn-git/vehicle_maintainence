import React, { useState, useEffect, useRef } from 'react';
import {
  Search,
  LayoutDashboard,
  Truck,
  Users,
  Activity,
  Wrench,
  Calendar,
  Package,
  Layers,
  Building2,
  Gauge,
  FileText,
  Bell,
  BarChart3,
  ShieldCheck,
  UserCheck,
  Settings,
  Sparkles,
  X,
  ArrowRight
} from 'lucide-react';
import { api } from '../api';

const PAGES = [
  { id: 'dashboard', label: 'Command Center', section: 'Overview', icon: LayoutDashboard },
  { id: 'vehicles', label: 'Vehicles Fleet', section: 'Fleet', icon: Truck },
  { id: 'owners', label: 'Vehicle Owners', section: 'Fleet', icon: Users },
  { id: 'telemetry', label: 'Usage & Workload Telemetry', section: 'Fleet', icon: Gauge },
  { id: 'services', label: 'Service Records & Jobs', section: 'Maintenance', icon: Wrench },
  { id: 'maintenance', label: 'Maintenance Planner & Calendar', section: 'Maintenance', icon: Calendar },
  { id: 'predictions', label: 'Maintenance Risk', section: 'Maintenance', icon: Activity },
  { id: 'predictive-ai', label: 'Predictive AI', section: 'AI Tools', icon: Sparkles },
  { id: 'inventory', label: 'Spare Parts Inventory & Stock', section: 'Operations', icon: Package },
  { id: 'operations', label: 'Service Centers & Operations', section: 'Operations', icon: Building2 },
  { id: 'documents', label: 'Vehicle Documents Vault', section: 'Records', icon: FileText },
  { id: 'alerts', label: 'Alerts & System Notifications', section: 'Records', icon: Bell },
  { id: 'reports', label: 'Cost Analytics & Reports', section: 'Analytics', icon: BarChart3 },
  { id: 'vehicle-analytics', label: 'Vehicle Analytics', section: 'Analytics', icon: Activity },
  { id: 'users', label: 'User Administration', section: 'Administration', icon: UserCheck },
  { id: 'audit', label: 'Audit Log & Change Trail', section: 'Administration', icon: ShieldCheck },
  { id: 'settings', label: 'System Settings & Diagnostics', section: 'Administration', icon: Settings },
];

export default function CommandPalette({ isOpen, onClose, onSelectView }) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [vehicleResults, setVehicleResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      setQuery('');
      setSelectedIndex(0);
      setVehicleResults([]);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [isOpen]);

  // Live vehicle search when user types 2+ characters
  useEffect(() => {
    if (query.trim().length >= 2) {
      setSearching(true);
      const timer = setTimeout(async () => {
        try {
          const res = await api.getVehicles({ search: query.trim(), per_page: 5 });
          setVehicleResults(res.items || res.vehicles || []);
        } catch (err) {
          console.error(err);
        } finally {
          setSearching(false);
        }
      }, 200);
      return () => clearTimeout(timer);
    } else {
      setVehicleResults([]);
      setSearching(false);
    }
  }, [query]);

  // Filter navigation items
  const filteredPages = PAGES.filter(p =>
    p.label.toLowerCase().includes(query.toLowerCase()) ||
    p.section.toLowerCase().includes(query.toLowerCase())
  );

  const totalItems = filteredPages.length + vehicleResults.length;

  const handleKeyDown = (e) => {
    if (e.key === 'Escape') {
      onClose();
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex(prev => (prev + 1) % (totalItems || 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex(prev => (prev - 1 + totalItems) % (totalItems || 1));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (selectedIndex < filteredPages.length) {
        const target = filteredPages[selectedIndex];
        if (target) {
          onSelectView(target.id);
          onClose();
        }
      } else {
        const v = vehicleResults[selectedIndex - filteredPages.length];
        if (v) {
          onSelectView('vehicles');
          onClose();
        }
      }
    }
  };

  if (!isOpen) return null;

  return (
    <div className="command-palette-backdrop" onClick={onClose}>
      <div className="command-palette-box" onClick={e => e.stopPropagation()}>
        {/* Search Input Bar */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
          padding: '16px 20px',
          borderBottom: '1px solid var(--border-subtle)',
          background: 'var(--bg-surface-elevated)',
        }}>
          <Search size={18} color="var(--accent)" />
          <input
            ref={inputRef}
            type="text"
            placeholder="Search views, fleet vehicles (e.g. MH-04), parts, reports..."
            value={query}
            onChange={e => {
              setQuery(e.target.value);
              setSelectedIndex(0);
            }}
            onKeyDown={handleKeyDown}
            style={{
              flex: 1,
              background: 'transparent',
              border: 'none',
              outline: 'none',
              color: 'var(--text-main)',
              fontSize: '0.95rem',
              fontFamily: 'inherit',
            }}
          />
          <kbd style={{
            fontSize: '0.675rem',
            padding: '2px 6px',
            background: 'var(--bg-card)',
            color: 'var(--text-dim)',
            border: '1px solid var(--border-subtle)',
            borderRadius: '4px',
          }}>
            ESC
          </kbd>
          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--text-dim)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
            }}
            aria-label="Close command palette"
          >
            <X size={18} />
          </button>
        </div>

        {/* Results List */}
        <div style={{ maxHeight: '380px', overflowY: 'auto', padding: '8px' }}>
          {/* Navigation Pages */}
          {filteredPages.length > 0 && (
            <div>
              <div style={{
                fontSize: '0.675rem',
                fontWeight: 750,
                color: 'var(--titanium)',
                textTransform: 'uppercase',
                letterSpacing: '0.08em',
                padding: '8px 12px 4px',
              }}>
                Navigation
              </div>
              {filteredPages.map((page, idx) => {
                const Icon = page.icon;
                const isSelected = selectedIndex === idx;
                return (
                  <div
                    key={page.id}
                    onClick={() => {
                      onSelectView(page.id);
                      onClose();
                    }}
                    onMouseEnter={() => setSelectedIndex(idx)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '10px 14px',
                      borderRadius: 'var(--radius-sm)',
                      background: isSelected ? 'var(--accent-soft)' : 'transparent',
                      color: isSelected ? 'var(--text-main)' : 'var(--text-muted)',
                      cursor: 'pointer',
                      borderLeft: isSelected ? '3px solid var(--accent)' : '3px solid transparent',
                      transition: 'all 0.1s ease',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      <Icon size={16} color={isSelected ? 'var(--accent)' : 'var(--text-dim)'} />
                      <span style={{ fontSize: '0.85rem', fontWeight: isSelected ? 600 : 500 }}>
                        {page.label}
                      </span>
                    </div>
                    <span style={{
                      fontSize: '0.675rem',
                      color: 'var(--titanium)',
                      textTransform: 'uppercase',
                      letterSpacing: '0.04em',
                    }}>
                      {page.section}
                    </span>
                  </div>
                );
              })}
            </div>
          )}

          {/* Vehicle Records Matches */}
          {vehicleResults.length > 0 && (
            <div style={{ marginTop: '8px', borderTop: '1px solid var(--border-subtle)', paddingTop: '6px' }}>
              <div style={{
                fontSize: '0.675rem',
                fontWeight: 750,
                color: 'var(--accent)',
                textTransform: 'uppercase',
                letterSpacing: '0.08em',
                padding: '8px 12px 4px',
              }}>
                Matching Fleet Vehicles
              </div>
              {vehicleResults.map((v, vIdx) => {
                const itemIdx = filteredPages.length + vIdx;
                const isSelected = selectedIndex === itemIdx;
                return (
                  <div
                    key={v.id}
                    onClick={() => {
                      onSelectView('vehicles');
                      onClose();
                    }}
                    onMouseEnter={() => setSelectedIndex(itemIdx)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '10px 14px',
                      borderRadius: 'var(--radius-sm)',
                      background: isSelected ? 'var(--accent-soft)' : 'transparent',
                      color: isSelected ? 'var(--text-main)' : 'var(--text-muted)',
                      cursor: 'pointer',
                      borderLeft: isSelected ? '3px solid var(--accent)' : '3px solid transparent',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      <Truck size={16} color={isSelected ? 'var(--accent)' : 'var(--text-dim)'} />
                      <div>
                        <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)', fontSize: '0.85rem' }}>
                          {v.registration_number}
                        </span>
                        <span style={{ marginLeft: '10px', fontSize: '0.8rem', color: 'var(--titanium)' }}>
                          {v.make} {v.model}
                        </span>
                      </div>
                    </div>
                    <span className={`badge badge-${v.status.toLowerCase().replace('_', '-')}`} style={{ fontSize: '0.65rem' }}>
                      {v.status}
                    </span>
                  </div>
                );
              })}
            </div>
          )}

          {totalItems === 0 && (
            <div style={{ padding: '36px 16px', textAlign: 'center', color: 'var(--titanium)', fontSize: '0.85rem' }}>
              No views or vehicles matching &ldquo;{query}&rdquo;
            </div>
          )}
        </div>

        {/* Footer Shortcut Hints */}
        <div style={{
          padding: '10px 16px',
          borderTop: '1px solid var(--border-subtle)',
          background: 'var(--carbon-black)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '0.72rem',
          color: 'var(--text-dim)',
        }}>
          <div style={{ display: 'flex', gap: '14px' }}>
            <span><kbd style={{ background: 'var(--bg-surface-elevated)', padding: '2px 5px', borderRadius: '3px' }}>&uarr;&darr;</kbd> Navigate</span>
            <span><kbd style={{ background: 'var(--bg-surface-elevated)', padding: '2px 5px', borderRadius: '3px' }}>Enter</kbd> Select</span>
            <span><kbd style={{ background: 'var(--bg-surface-elevated)', padding: '2px 5px', borderRadius: '3px' }}>Esc</kbd> Close</span>
          </div>
          <span style={{ color: 'var(--accent)', fontWeight: 600 }}>VEHIX</span>
        </div>
      </div>
    </div>
  );
}

