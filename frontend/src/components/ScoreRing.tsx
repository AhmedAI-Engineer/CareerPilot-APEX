import React, { useEffect, useState } from 'react';

interface ScoreRingProps {
  score: number;
  size?: number;
  strokeWidth?: number;
  label?: string;
  sublabel?: string;
  delta?: number;
}

export const ScoreRing: React.FC<ScoreRingProps> = ({
  score,
  size = 84,
  strokeWidth = 7,
  label,
  sublabel,
  delta,
}) => {
  const [animatedScore, setAnimatedScore] = useState(0);

  useEffect(() => {
    const timer = requestAnimationFrame(() => {
      setAnimatedScore(Math.min(100, Math.max(0, score)));
    });
    return () => cancelAnimationFrame(timer);
  }, [score]);

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (animatedScore / 100) * circumference;

  const gradId = React.useId();
  const stops =
    score >= 82
      ? ['#10B981', '#06B6D4'] // Emerald -> Cyan
      : score >= 66
        ? ['#6366F1', '#A855F7'] // Indigo -> Violet
        : ['#F59E0B', '#EF4444']; // Amber -> Red

  return (
    <div className="inline-flex flex-col items-center">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90 transform">
          <defs>
            <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor={stops[0]} />
              <stop offset="100%" stopColor={stops[1]} />
            </linearGradient>
          </defs>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke="currentColor"
            strokeWidth={strokeWidth}
            fill="transparent"
            className="text-slate-200/80 dark:text-slate-800"
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={`url(#${gradId})`}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            fill="transparent"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            style={{ transition: 'stroke-dashoffset 0.85s cubic-bezier(0.16, 1, 0.3, 1)' }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="font-display font-extrabold leading-none text-slate-900 dark:text-white" style={{ fontSize: size * 0.23 }}>
            {score.toFixed(score % 1 === 0 ? 0 : 1)}%
          </span>
          {label && (
            <span className="text-[9px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mt-0.5">
              {label}
            </span>
          )}
        </div>
      </div>
      {delta !== undefined && delta > 0 && (
        <span className="mt-1 px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border border-emerald-500/30">
          +{delta.toFixed(1)}% Boost
        </span>
      )}
      {sublabel && <span className="mt-1 text-[11px] font-semibold text-slate-500 dark:text-slate-400">{sublabel}</span>}
    </div>
  );
};
