import React from 'react';

export type BadgeVariant = 'ok' | 'warn' | 'danger' | 'info' | 'brand' | 'neutral';

interface BadgeProps {
  variant?: BadgeVariant;
  dot?: boolean;
  children: React.ReactNode;
  className?: string;
}

export function Badge({
  variant = 'neutral',
  dot = false,
  children,
  className = '',
}: BadgeProps) {
  return (
    <span className={`badge badge-${variant} ${className}`.trim()}>
      {dot && <span className="badge-dot" aria-hidden="true" />}
      {children}
    </span>
  );
}

export function getRiskBadgeVariant(riskCategory: string): BadgeVariant {
  const normalized = riskCategory.trim().toLowerCase();
  if (normalized === 'low') return 'ok';
  if (normalized === 'moderate') return 'warn';
  if (normalized === 'high') return 'danger';
  return 'neutral';
}
