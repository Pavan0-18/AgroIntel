import React from 'react';
import {
  Activity,
  Award,
  BarChart3,
  CloudLightning,
  FlaskConical,
  LucideIcon,
} from 'lucide-react';
import { TabId } from '../../types/agronomy';

interface TabNavigationProps {
  activeTab: TabId;
  onChange: (tab: TabId) => void;
}

const TABS: Array<{ id: TabId; label: string; icon: LucideIcon }> = [
  { id: 'ranking', label: 'Decision Ranking & SHAP', icon: Award },
  { id: 'yield', label: 'Conformal Intervals', icon: Activity },
  { id: 'risk', label: 'Climate Risk', icon: CloudLightning },
  { id: 'whatif', label: 'What-If Simulator', icon: FlaskConical },
  { id: 'research', label: 'Research Ablations', icon: BarChart3 },
];

export function TabNavigation({ activeTab, onChange }: TabNavigationProps) {
  return (
    <div className="tab-nav-wrapper">
      <nav className="tab-nav-list" role="tablist" aria-label="AgroIntel Analysis Views">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              className={`tab-nav-btn ${isActive ? 'active' : ''}`}
              onClick={() => onChange(tab.id)}
            >
              <Icon size={15} strokeWidth={1.75} />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
