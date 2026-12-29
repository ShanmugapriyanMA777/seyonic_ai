import React from 'react';
import { ShieldCheck } from 'lucide-react';

export function ApprovalDisclaimerBanner() {
  return (
    <div className="flex items-center justify-between gap-3 rounded-lg border border-[#7C83FF]/35 bg-[#7C83FF]/10 px-4 py-3">
      <div className="flex items-center gap-3">
        <ShieldCheck className="h-5 w-5 shrink-0 text-[#7C83FF]" />
        <p className="text-sm font-medium text-[#F8FAFC]">
          Approval records an engineering decision only. Seyonic AI does not execute remediation.
        </p>
      </div>
      <span className="shrink-0 rounded border border-[#1E2D44] bg-[#0D1422] px-2.5 py-1 font-mono text-xs text-[#94A3B8]">
        execution_permitted = false
      </span>
    </div>
  );
}
