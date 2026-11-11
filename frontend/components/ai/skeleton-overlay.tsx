"use client";

import React from "react";

interface SkeletonOverlayProps {
  isActive: boolean;
  accuracy: number;
}

export function SkeletonOverlay({ isActive, accuracy }: SkeletonOverlayProps) {
  if (!isActive) return null;

  // Kinetic landmark coordinates for anatomical pose simulation
  return (
    <svg
      viewBox="0 0 640 480"
      className="absolute inset-0 w-full h-full pointer-events-none z-20"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <linearGradient id="skeletonGlow" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#3b82f6" stopOpacity="0.9" />
          <stop offset="100%" stopColor="#8b5cf6" stopOpacity="0.9" />
        </linearGradient>
        <filter id="glowEffect" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="3" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>

      {/* Kinetic Skeletal Connectors */}
      <g stroke="url(#skeletonGlow)" strokeWidth="3" filter="url(#glowEffect)" strokeLinecap="round">
        {/* Head and Neck */}
        <line x1="320" y1="100" x2="320" y2="135" />

        {/* Shoulder Line */}
        <line x1="260" y1="160" x2="380" y2="160" />

        {/* Left Arm */}
        <line x1="260" y1="160" x2="230" y2="230" />
        <line x1="230" y1="230" x2="210" y2="290" />

        {/* Right Arm */}
        <line x1="380" y1="160" x2="410" y2="230" />
        <line x1="410" y1="230" x2="430" y2="290" />

        {/* Spine / Torso */}
        <line x1="320" y1="135" x2="320" y2="260" />

        {/* Pelvic Line */}
        <line x1="280" y1="260" x2="360" y2="260" />

        {/* Left Leg */}
        <line x1="280" y1="260" x2="275" y2="350" />
        <line x1="275" y1="350" x2="270" y2="430" />

        {/* Right Leg */}
        <line x1="360" y1="260" x2="365" y2="350" />
        <line x1="365" y1="350" x2="370" y2="430" />
      </g>

      {/* Anatomical Landmark Nodes */}
      <g filter="url(#glowEffect)">
        {/* Head / Crown */}
        <circle cx="320" cy="100" r="14" fill="#60a5fa" fillOpacity="0.2" stroke="#60a5fa" strokeWidth="2" />
        <circle cx="320" cy="100" r="4" fill="#ffffff" />

        {/* Neck */}
        <circle cx="320" cy="135" r="5" fill="#38bdf8" />

        {/* Shoulders */}
        <circle cx="260" cy="160" r="6" fill="#38bdf8" />
        <circle cx="380" cy="160" r="6" fill="#38bdf8" />

        {/* Elbows */}
        <circle cx="230" cy="230" r="5" fill="#818cf8" />
        <circle cx="410" cy="230" r="5" fill="#818cf8" />

        {/* Wrists */}
        <circle cx="210" cy="290" r="5" fill="#a78bfa" />
        <circle cx="430" cy="290" r="5" fill="#a78bfa" />

        {/* Hips */}
        <circle cx="280" cy="260" r="6" fill="#38bdf8" />
        <circle cx="360" cy="260" r="6" fill="#38bdf8" />

        {/* Knees */}
        <circle cx="275" cy="350" r="5" fill="#818cf8" />
        <circle cx="365" cy="350" r="5" fill="#818cf8" />

        {/* Ankles */}
        <circle cx="270" cy="430" r="5" fill="#a78bfa" />
        <circle cx="370" cy="430" r="5" fill="#a78bfa" />
      </g>

      {/* Dynamic Angular Arc Callout */}
      <g transform="translate(325, 125)">
        <rect x="0" y="0" width="75" height="22" rx="4" fill="#0f172a" fillOpacity="0.85" stroke="#3b82f6" strokeWidth="1" />
        <text x="37" y="15" fill="#60a5fa" fontSize="10" fontWeight="bold" textAnchor="middle">
          ROM: 89°
        </text>
      </g>

      <g transform="translate(265, 340)">
        <rect x="0" y="0" width="85" height="22" rx="4" fill="#0f172a" fillOpacity="0.85" stroke="#10b981" strokeWidth="1" />
        <text x="42" y="15" fill="#34d399" fontSize="10" fontWeight="bold" textAnchor="middle">
          Knee: 178°
        </text>
      </g>
    </svg>
  );
}

