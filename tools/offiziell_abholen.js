/* Zoopedia PZ2 – Daten der offiziellen Zoopedia einsammeln (für den Update-Abgleich mit Claude).
   Läuft im eingebauten Browser auf https://www.planetzoogame.com (eine beliebige Seite dort öffnen, dann dieses Skript ausführen).
   Ergebnis: window.__zp = { stand, updates: [...], animals: { InternalName: {...} } }
   Abholen in Stücken (< 240 000 Zeichen): window.__zpChunk(0), window.__zpChunk(1), … – window.__zpInfo() zeigt Fortschritt und Anzahl der Stücke. */
(() => {
  const rev = arr => { const memo = new Map(); const R = i => { if (typeof i !== "number") return i; if (i < 0) return undefined; if (memo.has(i)) return memo.get(i);
    const v = arr[i]; let out;
    if (Array.isArray(v)) { if (typeof v[0] === "string" && ["ShallowReactive","Reactive","Ref","ShallowRef","EmptyRef","EmptyShallowRef","NuxtError","Set","Map","Date","RegExp","BigInt"].includes(v[0])) {
        out = v[0] === "Date" ? v[1] : v[0] === "Set" ? v.slice(1).map(R) : v[0] === "Map" ? {} : R(v[1]); memo.set(i, out); return out; }
      out = []; memo.set(i, out); v.forEach(x => out.push(R(x))); return out; }
    if (v && typeof v === "object") { out = {}; memo.set(i, out); for (const k in v) out[k] = R(v[k]); return out; }
    memo.set(i, v); return v; }; return R(0); };
  const page = async p => new DOMParser().parseFromString(await (await fetch(p)).text(), "text/html");
  const nuxt = d => rev(JSON.parse(d.getElementById("__NUXT_DATA__").textContent)).data;
  const morphs = d => [...d.querySelectorAll(".c-pz2-zoopedia-lifecycle__colourmorphs li[title]")].map(l => [l.title, ((l.querySelector("img") || {}).getAttribute?.("src")) || ""]);
  const Z = window.__zp = { stand: new Date().toISOString(), updates: [], animals: {}, done: 0, total: 0, err: [], fertig: false };
  (async () => {
    /* Offizielle Update-Hinweise (Liste) */
    try { const u = await page("/2/news"); Z.updates = [...new Set([...u.querySelectorAll('a[href^="/2/updates/"]')].map(a => a.getAttribute("href")))]; } catch (e) { Z.err.push("updates " + e); }
    /* Liste aller Tiere (deutsche Seite) */
    const list = nuxt(await page("/de-DE/2/zoopedia"));
    const key = Object.keys(list).filter(k => list[k] && Array.isArray(list[k].animals)).sort((x, y) => list[y].animals.length - list[x].animals.length)[0]; // größte Liste = alle Tiere
    const all = list[key].animals;
    Z.total = all.length;
    let i = 0;
    const work = async () => { while (i < all.length) { const a = all[i++];
      try {
        const slug = a.Slugs && a.Slugs["de-DE"];
        const d = await page("/de-DE/2/zoopedia/" + encodeURIComponent(slug));
        const data = nuxt(d);
        const k = Object.keys(data).find(x => x.startsWith("zoopedia-species-"));
        const z = k ? data[k].zoopedia : null;
        const h1 = d.querySelector("h1");
        const txt = d.body.innerText; const lat = (txt.match(new RegExp((h1 ? h1.textContent.trim() : "") + "\\s*([A-Z][a-z]+ [a-z]+(?: [a-z]+)?)")) || [])[1] || "";
        Z.animals[a.InternalName] = { name: h1 ? h1.textContent.trim() : slug, sci: lat, list: { RevealDate: a.RevealDate, ContentPack: a.ContentPack, EnclosureTypes: a.EnclosureTypes,
          ShoalFish: a.ShoalFish, Biomes: a.Biomes, Continents: a.Continents, Class: a.Class, Order: a.Order, Family: a.Family, Genus: a.Genus,
          ConservationStatus: a.ConservationStatus, Barrier: a.Barrier, Slugs: a.Slugs },
          zoo: z && { summary: z.summary, zooHabitat: z.zooHabitat, lifecycle: z.lifecycle }, morphs: morphs(d),
          img: (d.querySelector('meta[property="og:image"]') || {}).content || "" };
      } catch (e) { Z.err.push(a.InternalName + " " + e); }
      Z.done++; } };
    await Promise.all([work(), work(), work(), work(), work(), work()]);
    Z.fertig = true;
  })().catch(e => Z.err.push(String(e)));
  window.__zpInfo = () => { const s = JSON.stringify({ stand: Z.stand, updates: Z.updates, animals: Z.animals }); return { fertig: Z.fertig, done: Z.done, total: Z.total, fehler: Z.err.slice(0, 5), stuecke: Math.ceil(s.length / 230000) }; };
  window.__zpChunk = n => "ZPCHUNK" + n + ":" + JSON.stringify({ stand: Z.stand, updates: Z.updates, animals: Z.animals }).slice(n * 230000, (n + 1) * 230000);
  return "gestartet";
})();
