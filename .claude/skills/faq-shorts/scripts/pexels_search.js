// Run in the built-in browser on any https://www.pexels.com page (javascript_tool), after
// replacing QUERIES. Returns, per query, up to 8 results as "id slug thumbnailUrl".
// Uses the site's normal search pages from inside a normal browser tab; if Pexels shows a
// challenge page instead, stop and tell the user — never try to get around it.
const QUERIES = { video: ["cancer cell", "sugar cubes"], photo: ["avocado nuts"] };

const out = {};
for (const [kind, list] of Object.entries(QUERIES)) {
  for (const q of list) {
    const url =
      kind === "video"
        ? `/search/videos/${encodeURIComponent(q)}/?orientation=portrait`
        : `/search/${encodeURIComponent(q)}/?orientation=landscape`;
    const html = await (await fetch(url)).text();
    const link = kind === "video" ? /\/video\/([a-z0-9-]+)-(\d+)\//g : /\/photo\/([a-z0-9-]+)-(\d+)\//g;
    const seen = new Map();
    let m;
    while ((m = link.exec(html)) && seen.size < 8) if (!seen.has(m[2])) seen.set(m[2], m[1]);
    out[`${kind}: ${q}`] = [...seen].map(([id, slug]) => {
      const thumb = html.match(
        new RegExp(`https://images\\.pexels\\.com/(?:videos|photos)/${id}/[^"'\\s?]+`),
      );
      return `${id} ${slug} ${thumb ? thumb[0] : ""}`;
    });
  }
}
out;
