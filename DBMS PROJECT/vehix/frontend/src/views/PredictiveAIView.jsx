import React from 'react';
import { Sparkles } from 'lucide-react';
import DashboardVehicleChat from '../components/DashboardVehicleChat';

export default function PredictiveAIView() {
  return (
    <div className="view-container">
      <div className="view-header">
        <div className="view-title-group">
          <h1>
            <Sparkles size={24} color="var(--accent)" />
            Predictive AI
          </h1>
          <p>Ask questions about a vehicle’s records and maintenance guidance.</p>
        </div>
      </div>
      <DashboardVehicleChat />
    </div>
  );
}
