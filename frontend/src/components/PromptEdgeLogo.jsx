import { useEffect, useState } from "react";

/**
 * PromptEdge Logo — image-based with brand-consistent animation
 *
 * - Expanded: full lockup + soft green shimmer sweep (4s cycle) + ambient glow
 * - Collapsed: mark only + always-on gentle pulsing glow
 * - On mount: fade-in
 */

export default function PromptEdgeLogo({
  size = 32,
  showText = true,
  collapsed = false,
}) {
  const markSrc = "/logo-mark.png";
  const fullSrc = "/logo-full.png";
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    const t = setTimeout(() => setMounted(true), 50);
    return () => clearTimeout(t);
  }, []);

  // ---- Collapsed mode ----
  if (collapsed || !showText) {
    return (
      <div
        className={`relative shrink-0 transition-all duration-700 ${
          mounted ? "opacity-100 scale-100" : "opacity-0 scale-95"
        }`}
        style={{ height: size, width: size }}
      >
        {/* Always-on gentle pulsing glow */}
        <div
          className="absolute inset-0 rounded-full animate-gentle-pulse"
          style={{
            boxShadow: "0 0 16px rgba(36, 230, 172, 0.4)",
            pointerEvents: "none",
          }}
        />
        <img
          src={markSrc}
          alt="PromptEdge"
          className="relative object-contain w-full h-full"
          onError={(e) => {
            e.currentTarget.src = fullSrc;
          }}
        />
      </div>
    );
  }

  // ---- Expanded mode (full lockup) ----
  return (
    <div
      className={`relative overflow-hidden transition-all duration-700 ${
        mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-1"
      }`}
      style={{ height: size * 1.4 }}
    >
      {/* Soft ambient glow beneath — always on, gentle pulse */}
      <div
        className="absolute inset-0 animate-gentle-pulse pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse at center, rgba(36,230,172,0.15) 0%, transparent 70%)",
        }}
      />

      {/* Shimmer sweep — slow light moving left → right */}
      <div
        className="absolute inset-0 pointer-events-none animate-logo-shimmer"
        style={{
          background:
            "linear-gradient(90deg, transparent 0%, rgba(36,230,172,0.35) 50%, transparent 100%)",
          mixBlendMode: "screen",
        }}
      />

      {/* Logo image */}
      <img
        src={fullSrc}
        alt="PromptEdge — AI Security Gateway"
        className="relative object-contain h-full max-w-full"
      />
    </div>
  );
}