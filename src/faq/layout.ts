import { useVideoConfig } from "remotion";

/**
 * Positions and sizes of the overlays for the clip's frame. The house style was designed for
 * 9:16 (1080x1920) and keeps those exact numbers there; 4:5, 1:1 and 16:9 get a compact header
 * in the top-left corner and everything else scaled to the shorter side.
 */
export const useLayout = () => {
  const { width, height } = useVideoConfig();
  const tall = height / width >= 1.6;
  const u = Math.min(width, height) / 1080;
  const wide = width / height > 1.2;
  return {
    tall,
    wide,
    u,
    header: tall
      ? { top: 150, left: 60, right: 60, badge: 120, font: 52, gap: 18, row: false }
      : { top: 40 * u, left: 44 * u, right: wide ? width * 0.4 : 44 * u, badge: 84 * u, font: 38 * u, gap: 10 * u, row: true },
    caption: { bottom: tall ? 170 : 56 * u, side: tall ? 80 : width * 0.08, font: (tall ? 56 : 52) * u, stroke: 8 * u },
    presenter: { left: tall ? 80 : 50 * u, bottom: tall ? 480 : 200 * u, scale: tall ? 1 : 0.85 * u },
    banner: { top: tall ? 160 : 44 * u, bottom: tall ? 400 : 170 * u, scale: tall ? 1 : 0.85 * u },
    slide: { ribbonTop: tall ? 170 : 40 * u, top: tall ? 300 : 150 * u, bottom: tall ? 330 : 150 * u, ribbonFont: (tall ? 54 : 46) * u },
  };
};
