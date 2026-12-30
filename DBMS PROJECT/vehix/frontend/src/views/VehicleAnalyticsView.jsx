import React, { useEffect, useMemo, useState } from 'react';
import { Activity, BarChart3, Gauge, TrendingUp } from 'lucide-react';
import { api } from '../api';

function getVehicleList(response) {
  if (Array.isArray(response)) return response;
  return response?.vehicles || response?.items || [];
}

function formatDate(value) {
  if (!value) return 'Date unavailable';
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? 'Date unavailable'
    : date.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
}

function formatInr(value) {
  return `₹${Number(value || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`;
}

function getServiceDate(record) {
  return record.completion_date || record.start_date || '';
}

function isValidNumber(value) {
  return value !== null && value !== '' && Number.isFinite(Number(value));
}

function OdometerChart({ data }) {
  const width = 620;
  const height = 280;
  const padding = { top: 18, right: 22, bottom: 52, left: 84 };
  const values = data.map((item) => item.odometer);
  const minimum = Math.min(...values);
  const maximum = Math.max(...values);
  const range = maximum - minimum || 1;
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const points = data.map((item, index) => ({
    ...item,
    x: padding.left + (index / Math.max(data.length - 1, 1)) * plotWidth,
    y: padding.top + ((maximum - item.odometer) / range) * plotHeight,
  }));
  const polyline = points.map((point) => `${point.x},${point.y}`).join(' ');

  return (
    <svg className="vehicle-analytics-svg" viewBox={`0 0 ${width} ${height}`} role="img"
      aria-label={`Odometer history from ${minimum.toLocaleString('en-IN')} to ${maximum.toLocaleString('en-IN')} kilometres.`}>
      {[0, 1, 2, 3].map((step) => {
        const y = padding.top + (step / 3) * plotHeight;
        const value = maximum - (step / 3) * range;
        return (
          <g key={step}>
            <line x1={padding.left} y1={y} x2={width - padding.right} y2={y} className="vehicle-analytics-gridline" />
            <text x={padding.left - 8} y={y + 4} textAnchor="end" className="vehicle-analytics-axis-label">
              {Math.round(value).toLocaleString('en-IN')} km
            </text>
          </g>
        );
      })}
      <polyline points={polyline} className="vehicle-analytics-line" />
      {points.map((point, index) => (
        <g key={`${point.date}-${index}`}>
          <title>{`${point.date} · ${point.service} · ${point.odometer.toLocaleString('en-IN')} km`}</title>
          <circle cx={point.x} cy={point.y} r="4" className="vehicle-analytics-line-point" />
          {(index === 0 || index === points.length - 1 || points.length <= 5) && (
            <text x={point.x} y={height - padding.bottom + 18} textAnchor="middle" className="vehicle-analytics-axis-label">
              {point.date}
            </text>
          )}
        </g>
      ))}
    </svg>
  );
}

function ServiceCostChart({ data }) {
  const width = 620;
  const height = 280;
  const padding = { top: 18, right: 22, bottom: 52, left: 84 };
  const maximum = Math.max(...data.map((item) => item.cost), 1);
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const bandWidth = plotWidth / data.length;
  const barWidth = Math.min(42, bandWidth * 0.62);

  return (
    <svg className="vehicle-analytics-svg" viewBox={`0 0 ${width} ${height}`} role="img"
      aria-label={`Recorded service costs for ${data.length} completed services, with a maximum of ${formatInr(maximum)}.`}>
      {[0, 1, 2, 3].map((step) => {
        const y = padding.top + (step / 3) * plotHeight;
        const value = maximum - (step / 3) * maximum;
        return (
          <g key={step}>
            <line x1={padding.left} y1={y} x2={width - padding.right} y2={y} className="vehicle-analytics-gridline" />
            <text x={padding.left - 8} y={y + 4} textAnchor="end" className="vehicle-analytics-axis-label">
              {formatInr(value)}
            </text>
          </g>
        );
      })}
      {data.map((item, index) => {
        const barHeight = (item.cost / maximum) * plotHeight;
        const x = padding.left + index * bandWidth + (bandWidth - barWidth) / 2;
        const y = padding.top + plotHeight - barHeight;
        return (
          <g key={`${item.date}-${index}`}>
            <title>{`${item.date} · ${item.service} · ${formatInr(item.cost)}`}</title>
            <rect x={x} y={y} width={barWidth} height={Math.max(barHeight, 1)} rx="4" className="vehicle-analytics-bar" />
            {(index === 0 || index === data.length - 1 || data.length <= 5) && (
              <text x={x + barWidth / 2} y={height - padding.bottom + 18} textAnchor="middle" className="vehicle-analytics-axis-label">
                {item.date}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

function ServiceComparison({ latest, previous }) {
  if (!latest || !previous) {
    return (
      <div className="vehicle-analytics-empty">
        Two completed service records are needed to compare changes.
      </div>
    );
  }

  const latestCost = Number(latest.total_cost || 0);
  const previousCost = Number(previous.total_cost || 0);
  const costDifference = latestCost - previousCost;
  const mileageDifference = isValidNumber(latest.odometer_reading) && isValidNumber(previous.odometer_reading)
    ? Number(latest.odometer_reading) - Number(previous.odometer_reading)
    : null;

  return (
    <div className="vehicle-analytics-comparison">
      <div className="vehicle-analytics-record">
        <span>Previous completed service</span>
        <strong>{formatDate(getServiceDate(previous))}</strong>
        <small>{previous.service_type || 'Service'} · {formatInr(previousCost)}</small>
      </div>
      <div className="vehicle-analytics-comparison-arrow" aria-hidden="true">→</div>
      <div className="vehicle-analytics-record current">
        <span>Latest completed service</span>
        <strong>{formatDate(getServiceDate(latest))}</strong>
        <small>{latest.service_type || 'Service'} · {formatInr(latestCost)}</small>
      </div>
      <div className="vehicle-analytics-deltas">
        <div>
          <span>Cost change</span>
          <strong className={costDifference > 0 ? 'increase' : costDifference < 0 ? 'decrease' : ''}>
            {costDifference > 0 ? '+' : costDifference < 0 ? '−' : ''}
            {formatInr(Math.abs(costDifference))}
            {previousCost > 0 && ` (${costDifference > 0 ? '+' : ''}${((costDifference / previousCost) * 100).toFixed(1)}%)`}
          </strong>
        </div>
        <div>
          <span>Odometer difference</span>
          <strong>
            {mileageDifference === null ? 'Not recorded' : `${mileageDifference.toLocaleString('en-IN')} km`}
          </strong>
        </div>
      </div>
    </div>
  );
}

export default function VehicleAnalyticsView() {
  const [vehicles, setVehicles] = useState([]);
  const [selectedVehicleId, setSelectedVehicleId] = useState('');
  const [serviceRecords, setServiceRecords] = useState([]);
  const [loadingVehicles, setLoadingVehicles] = useState(true);
  const [loadingRecords, setLoadingRecords] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    api.getVehicles({ per_page: 100 })
      .then((response) => {
        if (!active) return;
        const list = getVehicleList(response);
        setVehicles(list);
        setSelectedVehicleId((current) => current || (list.length ? String(list[0].id) : ''));
      })
      .catch((requestError) => {
        if (active) setError(requestError.message || 'Could not load vehicles for analysis.');
      })
      .finally(() => {
        if (active) setLoadingVehicles(false);
      });

    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!selectedVehicleId) {
      setServiceRecords([]);
      return undefined;
    }

    let active = true;
    setLoadingRecords(true);
    setError('');
    api.getVehicleHistory(Number(selectedVehicleId), { per_page: 100 })
      .then((response) => {
        if (active) setServiceRecords(Array.isArray(response.items) ? response.items : []);
      })
      .catch((requestError) => {
        if (!active) return;
        setServiceRecords([]);
        setError(requestError.message || 'Could not load this vehicle’s service history.');
      })
      .finally(() => {
        if (active) setLoadingRecords(false);
      });

    return () => { active = false; };
  }, [selectedVehicleId]);

  const selectedVehicle = vehicles.find((vehicle) => String(vehicle.id) === selectedVehicleId);
  const completedRecords = useMemo(() => serviceRecords
    .filter((record) => record.status === 'COMPLETED')
    .slice()
    .sort((left, right) => new Date(getServiceDate(left)) - new Date(getServiceDate(right))), [serviceRecords]);
  const chartRecords = completedRecords.slice(-12);
  const latest = completedRecords[completedRecords.length - 1];
  const previous = completedRecords[completedRecords.length - 2];
  const hasSyntheticEstimates = completedRecords.some(
    (record) => typeof record.notes === 'string' && record.notes.includes('[SYNTHETIC]')
  );
  const odometerData = chartRecords
    .filter((record) => isValidNumber(record.odometer_reading))
    .map((record) => ({
      date: formatDate(getServiceDate(record)),
      odometer: Number(record.odometer_reading),
      service: record.service_type || 'Service',
    }));
  const costData = chartRecords.map((record) => ({
    date: formatDate(getServiceDate(record)),
    cost: Number(record.total_cost || 0),
    service: record.service_type || 'Service',
  }));
  return (
    <div className="view-container">
      <div className="view-header">
        <div className="view-title-group">
          <h1><BarChart3 size={24} color="var(--accent)" /> Vehicle Analytics</h1>
          <p>Compare a vehicle’s latest completed service with its recorded history.</p>
        </div>
        <label className="vehicle-analytics-selector">
          <span>Vehicle</span>
          <select
            value={selectedVehicleId}
            onChange={(event) => setSelectedVehicleId(event.target.value)}
            disabled={loadingVehicles || !vehicles.length}
          >
            <option value="">{loadingVehicles ? 'Loading vehicles…' : 'No vehicles available'}</option>
            {vehicles.map((vehicle) => (
              <option key={vehicle.id} value={vehicle.id}>
                {vehicle.registration_number} · {vehicle.make} {vehicle.model}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error && <p className="login-error" role="alert">{error}</p>}

      {selectedVehicle && (
        <section className="vehicle-analytics-summary" aria-label="Selected vehicle summary">
          <div className="vehicle-analytics-vehicle">
            <Activity size={18} />
            <div>
              <strong>{selectedVehicle.registration_number}</strong>
              <span>{selectedVehicle.make} {selectedVehicle.model} · {selectedVehicle.year}</span>
            </div>
          </div>
          <div className="vehicle-analytics-kpi">
            <span>Current odometer</span>
            <strong><Gauge size={15} /> {Number(selectedVehicle.current_odometer || 0).toLocaleString('en-IN')} km</strong>
          </div>
          <div className="vehicle-analytics-kpi">
            <span>Completed records analyzed</span>
            <strong>{completedRecords.length}</strong>
          </div>
        </section>
      )}

      {loadingRecords ? (
        <div className="vehicle-analytics-empty" aria-live="polite">Loading saved service history…</div>
      ) : (
        <>
          <section className="glass-panel vehicle-analytics-panel">
            <div className="vehicle-analytics-panel-heading">
              <div>
                <h2><TrendingUp size={18} /> Latest vs previous service</h2>
                <p>Compare recorded costs and odometer readings; this does not predict future costs.</p>
              </div>
            </div>
            <ServiceComparison latest={latest} previous={previous} />
          </section>

          <div className="vehicle-analytics-charts">
            <section className="glass-panel vehicle-analytics-panel">
              <div className="vehicle-analytics-panel-heading">
                <div>
                  <h2><Gauge size={18} /> Odometer history</h2>
                  <p>Recorded odometer at each completed service.</p>
                </div>
              </div>
              {odometerData.length < 2 ? (
                <div className="vehicle-analytics-empty">Not enough completed service readings to show a trend.</div>
              ) : (
                <div className="vehicle-analytics-chart"><OdometerChart data={odometerData} /></div>
              )}
            </section>

            <section className="glass-panel vehicle-analytics-panel">
              <div className="vehicle-analytics-panel-heading">
                <div>
                  <h2><BarChart3 size={18} /> Recorded service costs</h2>
                  <p>Compare recorded totals across completed services in INR.</p>
                </div>
              </div>
              {costData.length < 2 ? (
                <div className="vehicle-analytics-empty">Not enough completed service costs to compare.</div>
              ) : (
                <div className="vehicle-analytics-chart"><ServiceCostChart data={costData} /></div>
              )}
              {hasSyntheticEstimates && (
                <p className="vehicle-analytics-disclaimer">Some service costs are labeled synthetic estimates in the saved records.</p>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
