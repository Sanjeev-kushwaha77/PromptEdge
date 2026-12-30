/**
 * PromptEdge Logo — user's image-based logo
 *
 * Uses two image files from /public:
 *   - /logo-full.png  (full lockup: mark + wordmark)  — expanded sidebar + login
 *   - /logo-mark.png  (PE mark only)                  — collapsed sidebar + favicon
 *
 * If your logo is .jpg instead of .png — change the file extension in the
 * src constants below (2 places).
 */

export default function PromptEdgeLogo({
  size = 32,
  showText = true,
  collapsed = false,
}) {
  // If mark file doesn't exist yet — fallback to full (looks slightly off
  // when collapsed, but won't break)
  const markSrc = "/logo-mark.png";
  const fullSrc = "/logo-full.png";

  if (collapsed || !showText) {
    // Collapsed — mark only
    return (
      <img
        src={markSrc}
        alt="PromptEdge"
        className="shrink-0 object-contain"
        style={{ height: size, width: size }}
        onError={(e) => {
          // Fallback to full if mark file missing
          e.currentTarget.src = fullSrc;
        }}
      />
    );
  }

  // Expanded — full lockup
  // full lockup is landscape — scale by height and let width auto
  return (
    <img
      src={fullSrc}
      alt="PromptEdge — AI Security Gateway"
      className="shrink-0 object-contain"
      style={{ height: size * 1.4, maxWidth: "100%" }}
    />
  );
}