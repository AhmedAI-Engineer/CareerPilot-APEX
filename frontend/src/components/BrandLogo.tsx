import React from 'react';

interface BrandLogoProps {
  size?: 'sm' | 'md' | 'lg';
  lightText?: boolean;
  showTagline?: boolean;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({
  size = 'md',
  lightText = false,
  showTagline = true,
}) => {
  const boxMap = {
    sm: 'h-8 w-8 rounded-xl',
    md: 'h-10 w-10 rounded-2xl',
    lg: 'h-12 w-12 rounded-2xl',
  };
  const svgMap = {
    sm: 'w-5 h-5',
    md: 'w-6 h-6',
    lg: 'w-7 h-7',
  };
  const titleMap = {
    sm: 'text-base',
    md: 'text-lg',
    lg: 'text-2xl',
  };

  return (
    <div className="inline-flex items-center gap-3 select-none group">
      <div
        className={`${boxMap[size]} relative flex items-center justify-center bg-gradient-to-br from-indigo-600 via-violet-600 to-cyan-500 shadow-lg shadow-indigo-500/25 ring-1 ring-white/20 transition-transform duration-300 group-hover:scale-105`}
      >
        {/* Bespoke Aerodynamic Vector Wing + Precision North-Star Compass Emblem */}
        <svg viewBox="0 0 36 36" fill="none" className={svgMap[size]} aria-hidden="true">
          <path
            d="M6.5 24.5L28.5 8.5L21.5 29.5L16.5 20.5L6.5 24.5Z"
            fill="white"
            fillOpacity="0.96"
          />
          <path
            d="M16.5 20.5L28.5 8.5L21.5 29.5"
            fill="url(#wingShade)"
            fillOpacity="0.35"
          />
          <circle cx="28.5" cy="8.5" r="2.7" fill="#34D399" />
          <circle cx="28.5" cy="8.5" r="4.8" stroke="#34D399" strokeOpacity="0.45" strokeWidth="1.2" />
          <defs>
            <linearGradient id="wingShade" x1="16" y1="8" x2="28" y2="30" gradientUnits="userSpaceOnUse">
              <stop stopColor="#0F172A" />
              <stop offset="1" stopColor="#4F46E5" stopOpacity="0" />
            </linearGradient>
          </defs>
        </svg>
      </div>

      <div className="leading-tight">
        <div className="flex items-center gap-1.5">
          <span
            className={`font-display font-extrabold tracking-tight ${titleMap[size]} ${
              lightText ? 'text-white' : 'text-slate-900 dark:text-white'
            }`}
          >
            Career<span className="bg-gradient-to-r from-indigo-500 via-violet-500 to-cyan-400 bg-clip-text text-transparent">Pilot</span>
          </span>
          <span className="px-1.5 py-0.5 text-[9px] font-extrabold uppercase tracking-wider rounded-md bg-gradient-to-r from-indigo-500/20 to-cyan-500/20 text-indigo-600 dark:text-cyan-300 border border-indigo-400/30">
            APEX
          </span>
        </div>
        {showTagline && (
          <p className={`text-[11px] font-medium ${lightText ? 'text-indigo-200/90' : 'text-slate-500 dark:text-slate-400'}`}>
            AI Career Copilot & Exact ATS OS
          </p>
        )}
      </div>
    </div>
  );
};
