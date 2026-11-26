import { Composition, Folder } from "remotion";
import clips from "./faq/clips.json";
import { FaqShort } from "./faq/FaqShort";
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
          defaultProps={props}
        />
      ))}
    </Folder>
  );
};
