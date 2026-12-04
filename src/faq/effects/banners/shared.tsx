import React from "react";
import { fontFamily } from "../../font";
import { useLayout } from "../../layout";

export const RED = "#D7262E";

export type BannerProps = {
  /** Line 1 white on red, line 2 red on white. */
  lines: string[];
  /** Top: just under the platform's top bar. Bottom: just above the captions. */
  at: "top" | "bottom";
};

/** Positions the stacked headline blocks; every banner effect renders inside this. */
export const BannerStack: React.FC<{ at: BannerProps["at"]; children: React.ReactNode }> = ({ at, children }) => {
  const { banner: L } = useLayout();
  return (
    <div
      style={{
        position: "absolute",
        ...(at === "top" ? { top: L.top } : { bottom: L.bottom }),
        left: 40,
        right: 40,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: 10,
        fontFamily,
        transform: `scale(${L.scale})`,
        transformOrigin: at === "top" ? "50% 0%" : "50% 100%",
      }}
    >
      {children}
    </div>
  );
};

/** One headline block in the house colours; effects add their own animation styles. */
export const blockStyle = (first: boolean): React.CSSProperties => ({
  background: first ? RED : "rgba(255,255,255,0.95)",
  color: first ? "white" : RED,
  fontWeight: 900,
  fontSize: first ? 64 : 72,
  lineHeight: 1.1,
  padding: "10px 28px",
  boxShadow: "0 10px 30px rgba(0,0,0,0.3)",
});
