// Fig1 Atlas · Nature: client-side gallery. Loads index.json once and filters in the browser,
// so it stays responsive at twenty thousand records: one linear scan over precomputed haystacks,
// and only 48 plates in the DOM at a time.
const REPO = "https://github.com/pengzhangzhi/Fig1-Atlas-Nature";

// The nine roles, from references/roles.md. Ids, names and wording are kept in step with that file.
const ROLES = {
  "concept-schematic": { name: "Concept schematic",
    argues: "the proposed idea, design or mechanism works as follows, and should do what we claim",
    look: "mostly schematic or cartoon — labelled arrows, stages, components — sometimes with a simulation or a small confirming plot; little or no raw data",
    pick: "the novelty is an idea or design the reader must understand before any evidence makes sense" },
  "headline-result": { name: "Headline result",
    argues: "here is the core finding, already backed by data",
    look: "data-dense panels — micrographs, blots, structures, bar or line plots with statistics, often perturbation against control or rescue; any schematic is small",
    pick: "the main discovery can be shown right away and the rest of the paper explains or extends it" },
  "study-design": { name: "Study design overview",
    argues: "this is how the study was set up, so the later analyses can be trusted",
    look: "flow or CONSORT diagrams, maps of sampling sites, task timelines and pipeline boxes, with at most a summary plot of the data collected",
    pick: "the contribution is the data or the analysis, and readers need the design or provenance first" },
  "gap-framing": { name: "Gap and contrast framing",
    argues: "existing approaches fail in a specific way, and ours removes that limitation",
    look: "a side-by-side “prior work against this work” layout of schemes, reactions or a baseline-limitation plot, often with crossed-out or highlighted pathways",
    pick: "the paper's value depends on showing a clear shortfall in the prior art" },
  "background-primer": { name: "Background primer",
    argues: "this is the known architecture or pathway of the system, with the gaps the paper will examine",
    look: "a textbook-style diagram of a pathway, domain map, structure or device layout, with no new data; sites of interest are labelled",
    pick: "readers need orientation to an established system before new results are introduced" },
  "tool-validation": { name: "Tool build and validation",
    argues: "the new method, device or platform can be built and works as designed",
    look: "a workflow or device schematic plus a photo or micrograph of the real build, plus calibration or benchmark plots against known standards",
    pick: "the paper introduces a method or instrument whose trustworthiness must be shown first" },
  "clinical-motivation": { name: "Clinical motivation",
    argues: "in real populations the factor of interest is common and tracks with outcomes, so its mechanism is worth studying",
    look: "cohort-level plots — survival curves, group comparisons, trends over time, distributions across lineages; mainly quantitative, with no mechanism diagram",
    pick: "observational data supply the “why care” before mechanistic experiments" },
  "system-qualification": { name: "System qualification",
    argues: "the material, sample or model system is well characterized and has the properties the experiments need",
    look: "several characterization panels — spectra, diffraction, imaging, expression staining, physiological readouts — confirming identity, quality or fidelity to the target condition",
    pick: "later claims rest on the reader accepting that the system is what it is claimed to be" },
  "discovery-screen": { name: "Discovery screen",
    argues: "an unbiased screen or mapping narrows many candidates down to one, which is then validated",
    look: "a screen or mapping workflow, a ranked hit plot — volcano, Manhattan or heatmap — and validation panels for the single highlighted candidate",
    pick: "the subject was found by a systematic search, and the search is part of the argument" },
};
const PANELS = ["schematic", "quantitative plot", "micrograph/photo", "molecular structure", "cartoon organism",
  "flow/consort diagram", "gel/blot", "map", "sequence/alignment", "table", "text only"];
const EVIDENCE = { yes: "Contains new data", no: "No results at all" };
const DEEDS = { "cc-by": "https://creativecommons.org/licenses/by/4.0/", "cc-by-sa": "https://creativecommons.org/licenses/by-sa/4.0/",
  "cc0": "https://creativecommons.org/publicdomain/zero/1.0/" };
const LIC_NAME = { "cc-by": "CC BY 4.0", "cc-by-sa": "CC BY-SA 4.0", "cc0": "CC0 1.0" };

const PROMPT = `I'm writing a life-science paper and need a Figure 1.
My draft: {{path to your draft, or paste it here}}

Use Fig1 Atlas · Nature to design it: clone ${REPO} and follow its SKILL.md.
Show me 3 to 5 Figure 1s from published papers that do the same job for their argument as mine must, recommend one, and sketch how my content fills its layout. After I pick, draft the figure. Borrow the layout, never the artwork.`;

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = n => Number(n).toLocaleString("en-US");
const roleName = r => ROLES[r]?.name || r || "";
const srcLine = r => [r.journal, r.year].filter(Boolean).join(" ");
const cap1 = s => String(s).charAt(0).toUpperCase() + String(s).slice(1);
const hash = s => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
const node = html => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };

let INDEX = null;
async function loadIndex() { if (!INDEX) INDEX = await (await fetch("index.json")).json(); return INDEX; }

function chrome(active) {
  const nav = [["figures", "./", "Figures"], ["roles", "roles.html", "Nine roles"], ["use", "use.html", "Use it with an agent"]];
  const FAM = [["Fig1 Atlas", "https://pengzhangzhi.github.io/Fig1-Atlas/", "Figure 1s in machine learning"],
    ["Fig1 Atlas · Nature", "./", "Figure 1s in the life sciences"],
    ["StoryAtlas", "https://pengzhangzhi.github.io/StoryAtlas/", "how papers frame their work"],
    ["ExperimentAtlas", "https://pengzhangzhi.github.io/ExperimentAtlas/", "how claims are tested"],
    ["PlotAtlas", "https://pengzhangzhi.github.io/PlotAtlas/", "how results are plotted"]];
  document.getElementById("top").outerHTML = `<header class="top"><div class="brandbox"><a class="brand" href="./">Fig1 Atlas <i>Nature</i></a>
    <details class="family"><summary aria-label="The Atlas family">Atlas family</summary><ul>${FAM.map(([n, u, d], i) => `<li${i === 1 ? ' class="here"' : ""}><a href="${u}">${n}</a> <span>${d}</span></li>`).join("")}</ul></details></div><nav aria-label="Main">
    ${nav.map(([k, h, t]) => `<a href="${h}"${k === active ? ' aria-current="page"' : ""}>${t}</a>`).join("")}<a href="${REPO}">GitHub</a></nav></header>`;
  document.getElementById("foot").outerHTML = `<footer class="foot"><p>Every figure here belongs to its authors and is reproduced unmodified from the <a href="https://pmc.ncbi.nlm.nih.gov/tools/openftlist/">PMC Open Access Subset</a> under the licence the authors chose — CC BY, CC BY-SA or CC0. Each figure page carries the citation, a DOI link and that licence. Nothing under a more restrictive licence is shown.</p>
    <p>Captions, caption titles, abstracts and quotations are the papers' own words. Roles, claims, layouts, panel inventories, tags and descriptions are this atlas's reading of the figures and can be wrong.</p>
    <p>Authors: to correct or remove an entry, <a href="${REPO}/issues">open an issue</a>. Fig1 Atlas is a non-commercial project and is not affiliated with Springer Nature or with PubMed Central.</p></footer>`;
}

// A copyable prompt. {{…}} marks the part the reader replaces.
function promptBox(el, text, label = "Paste into Claude Code or Codex", note = "") {
  const shown = esc(text).replace(/\{\{(.+?)\}\}/g, '<span class="ph">$1</span>');
  const plain = text.replace(/\{\{(.+?)\}\}/g, "<$1>");
  el.innerHTML = `<div class="lbl"><span>${label}</span><button class="btn" type="button">Copy prompt</button></div><pre>${shown}</pre>${note ? `<p class="note">${note}</p>` : ""}`;
  const btn = el.querySelector("button"), pre = el.querySelector("pre");
  btn.onclick = async () => {
    try { await navigator.clipboard.writeText(plain); }
    catch { const r = document.createRange(); r.selectNodeContents(pre); const s = getSelection(); s.removeAllRanges(); s.addRange(r); try { document.execCommand("copy"); } catch {} }
    btn.textContent = "Copied"; btn.classList.add("done");
    setTimeout(() => { btn.textContent = "Copy prompt"; btn.classList.remove("done"); }, 1600);
  };
}

function entry(r, words = []) {
  const hl = s => { let h = esc(s); if (words.length) { const re = new RegExp("(" + words.map(w => esc(w).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "gi"); h = h.replace(re, "<mark>$1</mark>"); } return h; };
  const ar = r.ar ? Math.min(Math.max(r.ar, 0.75), 6) : 0;
  const dim = r.w && r.h ? ` width="${r.w}" height="${r.h}"` : "";
  const fig = r.thumb_url
    ? `<span class="plate"${ar ? ` style="aspect-ratio:${ar}"` : ""}><img loading="lazy" decoding="async"${dim} src="${esc(r.thumb_url)}" alt="Figure 1 of ${esc(r.title)}"></span>`
    : `<span class="plate none">${hl(r.layout)}<small>No image here: the figure is described and linked instead.</small></span>`;
  return `<a class="entry" href="paper.html?id=${encodeURIComponent(r.id)}"${ar ? ` style="--ar:${Math.min(Math.max(r.ar, 1), 3.2)}"` : ""}>${fig}
    <span class="cap"><b>${esc(roleName(r.role))}.</b> ${hl(r.claim)}</span>
    <span class="src"><span class="ti">${hl(r.title)}</span><span class="jr">${esc(srcLine(r))}</span></span></a>`;
}

// Masonry with a known aspect ratio per image: each entry goes to the shortest column, so order reads across.
function masonry(grid) {
  const GAP = 32, MIN = 330; let cols = [], h = [], n = 0, items = [];
  const build = () => { const k = Math.max(1, Math.floor((grid.clientWidth + GAP) / (MIN + GAP))); if (k === n) return false;
    n = k; grid.textContent = ""; cols = []; h = [];
    for (let i = 0; i < k; i++) { const c = document.createElement("div"); c.className = "col"; grid.append(c); cols.push(c); h.push(0); } return true; };
  const place = ([el, r]) => { const w = (grid.clientWidth - GAP * (n - 1)) / n;
    const est = (r.thumb_url ? w / Math.min(Math.max(r.ar || 2.3, 0.75), 6) : 130) + 160;
    let j = 0; for (let i = 1; i < n; i++) if (h[i] < h[j]) j = i; cols[j].append(el); h[j] += est; };
  new ResizeObserver(() => { if (build()) items.forEach(place); }).observe(grid);
  return { clear() { n = 0; items = []; build(); }, add(pairs) { if (!n) build(); pairs.forEach(p => { items.push(p); place(p); }); } };
}

async function gallery() {
  promptBox(document.getElementById("prompt"), PROMPT, "Paste into Claude Code or Codex",
    `The roles, and what this literature does with Figure 1, are on <a href="roles.html">the roles page</a>.`);
  const grid = document.getElementById("grid"), status = document.getElementById("status"), more = document.getElementById("more"), rail = document.getElementById("rail");
  let data;
  try { data = await loadIndex(); } catch { status.textContent = "The figure index did not load. Reload the page to try again."; return; }
  document.getElementById("count").textContent = num(data.length);

  // Counts are over the primary role only, which is also the only role the gallery filters on.
  const count = { role: {}, journal: {}, year: {}, panel: {}, evidence: {} };
  for (const r of data) {
    const ev = r.evidence ? "yes" : "no";
    count.role[r.role] = (count.role[r.role] || 0) + 1;
    count.journal[r.journal] = (count.journal[r.journal] || 0) + 1;
    count.year[r.year] = (count.year[r.year] || 0) + 1;
    count.evidence[ev] = (count.evidence[ev] || 0) + 1;
    (r.panel_mix || []).forEach(s => count.panel[s] = (count.panel[s] || 0) + 1);
    r._ev = ev;
    r._h = (r.title + " " + r.claim + " " + (r.tags || []).join(" ") + " " + r.layout + " " + (r.panel_mix || []).join(" ")).toLowerCase();
    r._k = hash(r.id);
  }
  const checks = (key, title, keys, label = cap1) => `<h2>${title}</h2>${keys.filter(k => count[key][k]).map(k =>
    `<label class="check"><input type="checkbox" data-f="${key}" value="${esc(k)}">${esc(label(k))}<span class="n">${num(count[key][k])}</span></label>`).join("")}`;
  const byCount = key => Object.keys(count[key]).sort((a, b) => count[key][b] - count[key][a]);
  rail.innerHTML = `<input type="search" id="q" placeholder="Search claims, titles, tags" aria-label="Search claims, titles and tags">
    <h2 class="rolehead">What the figure argues</h2>
    <div class="roles"><button class="rolebtn" type="button" data-role=""><span class="nm">All roles</span><span class="n">${num(data.length)}</span></button>
    ${Object.entries(ROLES).map(([k, v]) => `<button class="rolebtn" type="button" data-role="${k}"><span class="nm">${v.name}</span><span class="n">${num(count.role[k] || 0)}</span><span class="df">${v.argues}</span></button>`).join("")}</div>
    <details id="flt"><summary>Journal, year, panels</summary>
    ${checks("journal", "Journal", Object.keys(count.journal).sort(), s => s)}
    ${checks("year", "Year", Object.keys(count.year).sort((a, b) => b - a), s => s)}
    ${checks("panel", "What the panels are", PANELS.concat(byCount("panel").filter(k => !PANELS.includes(k))))}
    ${checks("evidence", "New data", ["yes", "no"], k => EVIDENCE[k])}
    <p class="hint">A quarter of the Figure 1s in this literature show no results at all.</p>
    <h2>Image</h2><label class="check"><input type="checkbox" id="img">Only entries with an image</label></details>`;
  const flt = document.getElementById("flt"), q = document.getElementById("q"), img = document.getElementById("img");
  if (matchMedia("(min-width: 901px)").matches) flt.open = true;

  // state lives in the URL so a filtered view can be linked
  const KEYS = ["journal", "year", "panel", "evidence"];
  const P = new URLSearchParams(location.search);
  let role = ROLES[P.get("role")] ? P.get("role") : "";
  q.value = P.get("q") || ""; img.checked = P.get("img") === "1";
  for (const key of KEYS) { const want = new Set((P.get(key) || "").split(",").filter(Boolean));
    rail.querySelectorAll(`input[data-f="${key}"]`).forEach(i => i.checked = want.has(i.value)); }

  const m = masonry(grid); let hits = [], shown = 0, words = [];
  const page = () => { const next = hits.slice(shown, shown + 48); shown += next.length;
    m.add(next.map(r => [node(entry(r, words)), r])); more.hidden = shown >= hits.length; };
  const apply = () => {
    const sel = {}; rail.querySelectorAll("input[data-f]:checked").forEach(i => (sel[i.dataset.f] ||= new Set()).add(i.value));
    words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    hits = data.filter(r => (!role || r.role === role)
      && (!sel.journal || sel.journal.has(r.journal)) && (!sel.year || sel.year.has(String(r.year)))
      && (!sel.panel || (r.panel_mix || []).some(s => sel.panel.has(s)))
      && (!sel.evidence || sel.evidence.has(r._ev))
      && (!img.checked || r.thumb_url) && words.every(w => r._h.includes(w)));
    hits.sort((a, b) => (a.thumb_url ? 0 : 1) - (b.thumb_url ? 0 : 1) || b.year - a.year || a._k - b._k);
    rail.querySelectorAll(".rolebtn").forEach(b => b.setAttribute("aria-pressed", b.dataset.role === role));
    const U = new URLSearchParams(); if (role) U.set("role", role); if (q.value.trim()) U.set("q", q.value.trim()); if (img.checked) U.set("img", "1");
    for (const k of KEYS) if (sel[k]) U.set(k, [...sel[k]].join(","));
    const qs = U.toString(); history.replaceState(null, "", qs ? "?" + qs : location.pathname);
    const filtered = !!qs, argues = role ? ` that argue “${ROLES[role].argues}”` : "";
    status.innerHTML = hits.length
      ? `${num(hits.length)} ${hits.length === 1 ? "figure" : "figures"}${esc(argues)}${filtered ? `<button type="button" id="clear">Clear filters</button>` : ""}`
      : `No figures match. Try fewer words or another role.<button type="button" id="clear">Clear filters</button>`;
    m.clear(); shown = 0; page();
  };
  let t; q.addEventListener("input", () => { clearTimeout(t); t = setTimeout(apply, 140); });
  rail.addEventListener("change", e => { if (e.target.matches("input[type=checkbox]")) apply(); });
  rail.addEventListener("click", e => { const b = e.target.closest(".rolebtn"); if (b) { role = b.dataset.role; apply(); } });
  status.addEventListener("click", e => { if (e.target.id === "clear") { role = ""; q.value = ""; rail.querySelectorAll("input[type=checkbox]").forEach(i => i.checked = false); apply(); } });
  more.onclick = page;
  apply();
}

async function paper() {
  const id = new URLSearchParams(location.search).get("id") || "", el = document.getElementById("paper");
  let m;
  try { m = await (await fetch(`p/${encodeURIComponent(id)}.json`)).json(); }
  catch { try { m = (await (await fetch("papers.json")).json())[id]; } catch {} }   // bundled preview builds
  if (!m) { el.innerHTML = `<p>There is no figure with the id <code>${esc(id)}</code>. <a href="./">See all figures</a>.</p>`; return; }
  document.title = `${m.title} · Fig1 Atlas · Nature`;
  const roleLink = r => `<a href="./?role=${r}">${esc(roleName(r))}</a>`;
  const lic = LIC_NAME[m.license] || (m.license_raw || m.license || "").toUpperCase();
  const deed = DEEDS[m.license] || m.license_statement || "";
  const licLink = deed ? `<a href="${esc(deed)}" target="_blank" rel="noopener">${esc(lic)}</a>` : esc(lic);
  const dim = m.thumb_w && m.thumb_h ? ` width="${m.thumb_w}" height="${m.thumb_h}"` : "";
  el.innerHTML = `<a class="back" href="./">All figures</a>
    <h1>${esc(m.title)}</h1>
    <p class="by">${esc(m.citation || [m.journal, m.year].filter(Boolean).join(" "))}</p>
    <figure class="figure">${m.image_url
      ? `<div class="plate"><img${dim} src="${esc(m.image_url)}" alt="Figure 1 of ${esc(m.title)}"></div>
         <figcaption>Figure 1 of this paper, reproduced unmodified. © the authors, licensed ${licLink}. Fig1 Atlas claims no rights in it; reuse it from the paper, under that licence, with attribution to the authors.</figcaption>`
      : `<div class="plate none">${esc(m.layout)}<small>The image is not hosted here. Open the figure in the <a href="${esc(m.pmc_url || m.url)}" target="_blank" rel="noopener">paper</a>.</small></div>`}</figure>
    <div class="cols"><div class="read">
      <p class="claim"><b>${esc(roleName(m.role))}.</b> ${esc(m.claim)}</p>
      <section class="band"><p class="who"><b>Below: this atlas's reading of the figure.</b> Written by a language model from the figure and the paper, not by the authors. It can be wrong.</p>
        <h2>Layout</h2><p>${esc(m.layout)}</p>
        <h2>What is drawn</h2><p>${esc(m.description)}</p>
        <h2>Does the figure carry results?</h2><p>${m.evidence ? "Yes — it contains new data." : "No — it is schematic or workflow only, with no results."}
          ${m.self_contained ? "A reader could state the paper's main claim from this figure alone." : "A reader could not state the paper's main claim from this figure alone; it sets the argument up."}</p>
      </section>
      <section class="band"><p class="who"><b>Below: the paper's own words</b>, quoted from the article.</p>
        <h2>The paper's caption</h2><p>${m.caption_title ? `<span class="capt">${esc(m.caption_title)}</span> ` : ""}${esc(m.caption)}</p>
        ${m.quote ? `<h2>Verified quotation</h2><blockquote>${esc(m.quote)}</blockquote>` : ""}
        <details><summary>Abstract</summary><p>${esc(m.abstract)}</p></details>
      </section>
    </div><aside class="facts">
      <h2>Role</h2><ul><li>${roleLink(m.role)}</li>${m.role2 ? `<li>${roleLink(m.role2)}</li>` : ""}</ul>
      <h2>Panels</h2><p>${esc((m.panel_mix || []).join(", ")) || "—"}</p>
      <h2>Style</h2><p>${esc((m.style || []).join(", ")) || "—"}</p>
      <h2>Tags</h2><ul>${(m.tags || []).map(t => `<li><a href="./?q=${encodeURIComponent(t)}">${esc(t)}</a></li>`).join("")}</ul>
      <p class="ours">Role, panels, style and tags are this atlas's labels.</p>
      <h2>Journal</h2><p>${esc([m.journal, m.year].filter(Boolean).join(" "))}</p>
      <h2>Atlas id</h2><p class="id">${esc(m.id)}</p>
    </aside></div>
    <section class="cred">
      <h2>Cite the paper, not the atlas</h2>
      <p class="cite">${esc((m.citation || "").replace(/\s*doi:.*$/i, "")) || esc(m.title)}</p>
      <ul>${m.doi ? `<li><a href="https://doi.org/${esc(m.doi)}" target="_blank" rel="noopener">doi:${esc(m.doi)}</a></li>` : (m.url ? `<li><a href="${esc(m.url)}" target="_blank" rel="noopener">Paper</a></li>` : "")}
        ${m.pmc_url ? `<li><a href="${esc(m.pmc_url)}" target="_blank" rel="noopener">PubMed Central</a></li>` : ""}
        ${m.pmid ? `<li><a href="https://pubmed.ncbi.nlm.nih.gov/${esc(m.pmid)}/" target="_blank" rel="noopener">PubMed</a></li>` : ""}
        <li>Licence: ${licLink}</li></ul>
      <p class="small">The figure is the authors' work, reproduced here unmodified from the PMC Open Access Subset under that licence. ${m.license === "cc-by-sa" ? "Share-alike: a derivative must carry the same licence. " : ""}${m.license === "cc0" ? "CC0: the authors waived copyright, but credit them anyway. " : ""}Borrow the layout for your own figure; do not reuse the artwork without following the licence.</p>
    </section>
    <div class="prompt template" id="prompt"></div>
    <section class="related" id="related" hidden></section>`;
  promptBox(document.getElementById("prompt"), `Design Figure 1 for my paper using Fig1 Atlas · Nature entry ${m.id} as the layout template.
My draft: {{path to your draft, or paste it here}}

Clone ${REPO}, run python3 scripts/show.py ${m.id} and python3 scripts/fetch_fig.py ${m.id}, then map my content onto that layout panel by panel and draft the figure. Borrow the layout, not the artwork.`, "Use this figure as your template");
  try {
    const data = await loadIndex(), tags = new Set(m.tags || []);
    const rel = data.filter(r => r.id !== m.id && r.thumb_url && r.role === m.role && r.ar >= 1.2 && r.ar <= 3.4)
      .map(r => [r, (r.tags || []).filter(t => tags.has(t)).length + (r.panel_mix || []).filter(p => (m.panel_mix || []).includes(p)).length * 0.5])
      .filter(x => x[1] > 0).sort((a, b) => b[1] - a[1] || hash(a[0].id) - hash(b[0].id)).slice(0, 6).map(x => x[0]);
    if (rel.length >= 3) { const s = document.getElementById("related"); s.hidden = false;
      s.innerHTML = `<h2>Figures that do the same job for their argument</h2><div class="row">${rel.map(r => entry(r)).join("")}</div>`; }
  } catch {}
}

async function roles() {
  const el = document.getElementById("roles");
  let data; try { data = await loadIndex(); } catch { data = []; }
  el.innerHTML = Object.entries(ROLES).map(([k, v]) => {
    const all = data.filter(x => x.role === k);
    const ex = all.filter(x => x.thumb_url && x.ar >= 1.2 && x.ar <= 3.2)
      .sort((a, b) => (b.conf ?? 0) - (a.conf ?? 0) || hash(a.id) - hash(b.id)).slice(0, 4);
    return `<section class="role" id="${k}"><h2>${v.name}</h2><p class="argues">The figure argues: ${v.argues}.</p>
      <dl><dt>Typical look</dt><dd>${v.look}</dd><dt>Pick it when</dt><dd>${v.pick}</dd><dt>Id</dt><dd><code>${k}</code></dd></dl>
      <div class="row">${ex.map(r => entry(r)).join("")}</div>
      ${all.length ? `<p style="margin-top:22px"><a href="./?role=${k}">See all ${num(all.length)} ${all.length === 1 ? "figure" : "figures"} with this role</a></p>` : ""}</section>`;
  }).join("");
}
