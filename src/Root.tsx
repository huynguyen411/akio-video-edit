import { Composition, Folder } from "remotion";
import clips from "./faq/clips.json";
import { FaqShort } from "./faq/FaqShort";
import { CUTAWAYS } from "./faq/cutaways";
import { FaqEffects } from "./faq/FaqEffects";
import { styleFor } from "./faq/styles";
import type { FaqClipEntry } from "./faq/types";

const faqClips = clips as FaqClipEntry[];

export const RemotionRoot: React.FC = () => {
  return (
    <Folder name="FAQ">
      {faqClips.map(({ id, width = 1080, height = 1920, style, ...props }) => (
        <Composition
          key={id}
          id={id}
          component={FaqShort}
          durationInFrames={props.durationInFrames}
          fps={30}
          width={width}
          height={height}
          defaultProps={{ ...props, cutaways: CUTAWAYS[id] ?? [], style: styleFor(id, style) }}
        />
      ))}
      <Composition id="FaqEffects" component={FaqEffects} durationInFrames={150} fps={30} width={1080} height={1920} />
    </Folder>
  );
};
