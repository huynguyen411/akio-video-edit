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
      {faqClips.map(({ id, ...props }) => (
        <Composition
          key={id}
          id={id}
          component={FaqShort}
          durationInFrames={props.durationInFrames}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={{ ...props, cutaways: CUTAWAYS[id] ?? [], style: styleFor(id) }}
        />
      ))}
      <Composition id="FaqEffects" component={FaqEffects} durationInFrames={150} fps={30} width={1080} height={1920} />
    </Folder>
  );
};
