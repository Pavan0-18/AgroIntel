export type TabId = 'ranking' | 'yield' | 'risk' | 'whatif' | 'research';

export type PostureId = 'Balanced' | 'Risk_Averse' | 'Yield_Maximizing';

export type SeasonId = 'Kharif' | 'Rabi' | 'Summer';

export const SEASONS: SeasonId[] = ['Kharif', 'Rabi', 'Summer'];

export const STATE_DISTRICT_MAP: Record<string, string[]> = {
  Karnataka: [
    'Bagalkot',
    'Belgaum',
    'Dharwad',
    'Raichur',
    'Mysore',
    'Bellary',
    'Bijapur',
    'Davanagere',
    'Gulbarga',
    'Hassan',
    'Mandya',
    'Shimoga',
  ],
  Maharashtra: [
    'Pune',
    'Ahmednagar',
    'Nagpur',
    'Solapur',
    'Nashik',
    'Kolhapur',
    'Aurangabad',
    'Amravati',
    'Jalgaon',
    'Satara',
  ],
  'Andhra Pradesh': [
    'Anantapur',
    'Kurnool',
    'Guntur',
    'Krishna',
    'Prakasam',
    'Chittoor',
    'East Godavari',
    'West Godavari',
  ],
  'Tamil Nadu': [
    'Coimbatore',
    'Madurai',
    'Thanjavur',
    'Salem',
    'Erode',
    'Tiruchirappalli',
    'Dindigul',
    'Vellore',
  ],
};

export interface PostureConfig {
  id: PostureId;
  label: string;
  shortLabel: string;
  audience: string;
  description: string;
  weights: {
    alpha: number;
    beta: number;
    gamma: number;
    delta: number;
  };
}

export const POSTURE_CONFIGS: Record<PostureId, PostureConfig> = {
  Balanced: {
    id: 'Balanced',
    label: 'Balanced Posture',
    shortLabel: 'Balanced',
    audience: 'General Advisory',
    description: 'Equal trade-off between suitability, conformal floor, and climate risk.',
    weights: { alpha: 0.3, beta: 0.35, gamma: 0.2, delta: 0.15 },
  },
  Risk_Averse: {
    id: 'Risk_Averse',
    label: 'Risk-Averse',
    shortLabel: 'Risk-Averse',
    audience: 'Smallholder Resilience',
    description: 'Heavily penalizes climate sensitivity and wide CQR uncertainty bands.',
    weights: { alpha: 0.2, beta: 0.25, gamma: 0.35, delta: 0.2 },
  },
  Yield_Maximizing: {
    id: 'Yield_Maximizing',
    label: 'Yield-Maximizing',
    shortLabel: 'Yield-Max',
    audience: 'Commercial Output',
    description: 'Prioritizes conservative yield potential with lower risk penalty.',
    weights: { alpha: 0.25, beta: 0.55, gamma: 0.1, delta: 0.1 },
  },
};

export interface WhatIfPreset {
  id: string;
  name: string;
  tempDeltaC: number;
  rainDeltaPct: number;
  moistureDeltaPct: number;
  description: string;
}

export const STANDARD_WHATIF_PRESETS: WhatIfPreset[] = [
  {
    id: 'normal',
    name: 'Normal Conditions',
    tempDeltaC: 0.0,
    rainDeltaPct: 0,
    moistureDeltaPct: 0,
    description: 'Baseline weather and soil moisture conditions.',
  },
  {
    id: 'moderate_drought',
    name: 'Moderate Drought',
    tempDeltaC: 0.5,
    rainDeltaPct: -25,
    moistureDeltaPct: -15,
    description: '25% seasonal rainfall deficit with +0.5°C warming.',
  },
  {
    id: 'severe_heatwave',
    name: 'Severe Heatwave',
    tempDeltaC: 3.5,
    rainDeltaPct: -10,
    moistureDeltaPct: -10,
    description: '+3.5°C thermal spike representing acute heat stress.',
  },
  {
    id: 'irrigation',
    name: 'Irrigation Intervention',
    tempDeltaC: 0.0,
    rainDeltaPct: 0,
    moistureDeltaPct: 25,
    description: '+25% soil moisture boost via supplemental irrigation.',
  },
  {
    id: 'compound_shock',
    name: 'Compound Climate Shock',
    tempDeltaC: 3.0,
    rainDeltaPct: -35,
    moistureDeltaPct: -25,
    description: 'Simultaneous -35% rainfall deficit and +3.0°C heat anomaly.',
  },
];
