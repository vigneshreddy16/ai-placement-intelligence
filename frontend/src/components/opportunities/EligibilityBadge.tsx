import React from 'react';
import { getEligibilityColors } from '../../lib/utils';
import type { EligibilityStatus } from '../../types';

interface EligibilityBadgeProps {
  status?: EligibilityStatus | string;
  size?: 'sm' | 'md';
}

export const EligibilityBadge: React.FC<EligibilityBadgeProps> = ({ status = 'Needs Verification', size = 'sm' }) => {
  const colors = getEligibilityColors(status);
  const pad = size === 'md' ? 'px-3 py-1 text-xs' : 'px-2.5 py-0.5 text-[11px]';
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold ${pad} ${colors.bg} ${colors.text} ${colors.border}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${colors.dot}`} />
      {status}
    </span>
  );
};
