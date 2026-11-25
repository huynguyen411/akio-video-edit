# Remotion video

<p align="center">
  <a href="https://github.com/remotion-dev/logo">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://github.com/remotion-dev/logo/raw/main/animated-logo-banner-dark.apng">
      <img alt="Animated Remotion Logo" src="https://github.com/remotion-dev/logo/raw/main/animated-logo-banner-light.gif">
    </picture>
  </a>
</p>

Welcome to your Remotion project!

## Project layout

Each video gets its own name (e.g. `faq`), used as a sub-folder in both `asset/` and `public/`.

```
asset/<video>/        # raw inputs — never loaded by code, git-ignored
  original/           # untouched source footage
  reference/          # style/edit references, for watching only
  resources/          # anything else (notes, project files, spare audio)
public/<video>/       # only media a composition actually loads
out/                  # rendered videos (git-ignored)
src/                  # compositions, registered in src/Root.tsx
```

**Why two media folders?** Remotion's `staticFile()` only reads from `public/`, and the whole folder is copied into every render bundle. Keeping raw and reference footage in `asset/` keeps renders fast; put only trimmed/converted copies of what you use in `public/<video>/`, and load them with:

```tsx
<Video src={staticFile("faq/footage.mp4")} />
```

**Git:** `asset/`, `out/` and large media in `public/` (`.mp4`, `.mov`, `.mp3`, `.wav`) are ignored, so video files never get committed. Back them up separately.

**Adding a new video:**

1. Create `asset/<video>/original/` and `asset/<video>/reference/` and drop the files in.
2. Export the clips you need into `public/<video>/`.
3. Add a composition in `src/` and register it in `src/Root.tsx`.
4. Render with `npx remotion render <CompositionId>` — output goes to `out/`.

## Commands

**Install Dependencies**

```console
npm i --loglevel=error
```

**Start Preview**

```console
npm run dev
```

**Render video**

```console
npx remotion render
```

**Upgrade Remotion**

```console
npx remotion upgrade
```

## Docs

Get started with Remotion by reading the [fundamentals page](https://www.remotion.dev/docs/the-fundamentals).

## Help

We provide help on our [Discord server](https://discord.gg/6VzzNDwUwV).

## Issues

Found an issue with Remotion? [File an issue here](https://github.com/remotion-dev/remotion/issues/new).

## License

Note that for some entities a company license is needed. [Read the terms here](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md).
