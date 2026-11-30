import { RED, type CaptionEffect } from "./shared";

/** The word being spoken sits on a red box. Bold and very readable over busy B-roll. */
export const BoxWord: CaptionEffect = ({ text, active }) => {
  const lead = text.startsWith(" ") ? " " : "";
  return (
    <span style={{ whiteSpace: "pre" }}>
      {lead}
      <span
        style={{
          display: "inline-block",
          padding: "0 10px",
          margin: "0 -10px",
          borderRadius: 12,
          background: active ? RED : "transparent",
          WebkitTextStroke: active ? "0px" : undefined,
        }}
      >
        {text.trimStart()}
      </span>
    </span>
  );
};
