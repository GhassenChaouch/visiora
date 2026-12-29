/* Runs inside the visited page. Returns numbers only; wording and scoring live in Python. */
() => {
  const root = document.documentElement, phone = window.matchMedia("(pointer: coarse)").matches;
  const width = root.clientWidth, scale = phone && width > 400 ? 390 / width : 1;
  const canvas = Object.assign(document.createElement("canvas"), { width: 1, height: 1 });
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  const cache = new Map(), styles = new Map();
  const css = (el) => styles.get(el) || (styles.set(el, getComputedStyle(el)), styles.get(el));
  const rgba = (value) => {
    if (!cache.has(value)) {
      ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = "#000"; ctx.fillStyle = value; ctx.fillRect(0, 0, 1, 1);
      const d = ctx.getImageData(0, 0, 1, 1).data;
      cache.set(value, [d[0], d[1], d[2], d[3] / 255]);
    }
    return cache.get(value);
  };
  const over = (top, under) => [0, 1, 2].map((i) => top[i] * top[3] + under[i] * (1 - top[3]));
  const light = (c) => { const [r, g, b] = c.map((v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  // Background colour behind an element, or null when a picture or overlay makes it unknowable.
  const backdrop = (el) => {
    const layers = [];
    for (let n = el; n; n = n.parentElement) {
      const s = css(n);
      if (s.backgroundImage !== "none" || s.opacity < 0.95) return null;
      const c = rgba(s.backgroundColor);
      if (c[3] > 0) layers.push(c);
      if (c[3] > 0.99) break;
      if (["absolute", "fixed", "sticky"].includes(s.position)) return null;
    }
    return layers.reverse().reduce((under, top) => over(top, under), [255, 255, 255]);
  };
  const visible = (el) => {
    const r = el.getBoundingClientRect(), s = css(el);
    return r.width > 1 && r.height > 1 && r.right > 0 && r.left < width && s.visibility === "visible" && s.opacity > 0.05 ? r : null;
  };
  const hue = ([r, g, b]) => {
    const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
    if (d < 60) return null;
    const h = max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return Math.round(h * 2) % 12;
  };

  let chars = 0, small = 0, judged = 0, faint = 0, long = 0, paragraphs = 0;
  const fonts = {}, hues = {}, smallText = [], faintText = [];
  const note = (list, text) => { if (list.length < 6) list.push(text.slice(0, 70)); };
  const walker = document.createTreeWalker(document.body || root, NodeFilter.SHOW_TEXT);
  for (let n, i = 0; (n = walker.nextNode()) && i < 4000; i++) {
    const text = n.data.trim(), el = n.parentElement;
    if (text.length < 2 || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|OPTION)$/.test(el.tagName) || !visible(el)) continue;
    const s = css(el), size = parseFloat(s.fontSize) * scale;
    chars += text.length;
    const font = s.fontFamily.split(",")[0].replace(/["']/g, "").trim().toLowerCase();
    fonts[font] = (fonts[font] || 0) + text.length;
    if (size < 11.5) { small += text.length; note(smallText, text); }
    const color = rgba(s.color), h = hue(color);
    if (h !== null) hues[h] = (hues[h] || 0) + 1;
    const bg = backdrop(el);
    if (bg && color[3] > 0.05) {
      const a = light(over(color, bg)), b = light(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
      const big = size >= 24 || (size >= 18.6 && s.fontWeight >= 700);
      // Below 1.4 it is almost always text over something we failed to see.
      if (ratio >= 1.4) { judged += text.length; if (ratio < (big ? 3 : 4.5)) { faint += text.length; note(faintText, text); } }
    }
    if (el.tagName === "P" && text.length > 200) {
      paragraphs++;
      if (el.getBoundingClientRect().width / (parseFloat(s.fontSize) * 0.48) > 115) long++;
    }
  }
  for (const el of [...document.querySelectorAll("body *")].slice(0, 6000)) {
    const r = visible(el);
    if (!r || r.width * r.height < 900) continue;
    const c = rgba(css(el).backgroundColor), h = c[3] > 0.5 ? hue(c) : null;
    if (h !== null) hues[h] = (hues[h] || 0) + 1;
  }
  let taps = 0, tiny = 0, crowd = 0;
  for (const el of document.querySelectorAll("a[href], button, input:not([type=hidden]), select")) {
    const r = visible(el);
    // The page is scrolled to the top, so this counts what competes on the first screen.
    if (r && r.top >= 0 && r.bottom <= innerHeight && r.right <= width + 5) crowd++;
    if (!r || (css(el).display === "inline" && el.closest("p, li") && el.closest("p, li").innerText.length > el.innerText.length + 20)) continue;
    const inner = el.querySelector("img, svg"), box = inner ? inner.getBoundingClientRect() : r;
    taps++;
    if (Math.max(r.height, box.height) * scale < 24 || Math.max(r.width, box.width) * scale < 24) tiny++;
  }
  let images = 0, stretched = 0, blurry = 0;
  for (const img of document.images) {
    const r = visible(img);
    if (!r || r.width < 60 || r.height < 60 || !img.naturalWidth) continue;
    images++;
    const s = css(img), vector = /\.svg|image\/svg/i.test(img.currentSrc);
    const drift = (r.width / r.height) / (img.naturalWidth / img.naturalHeight);
    if (s.objectFit === "fill" && !vector && s.transform === "none" && (drift > 1.12 || drift < 0.89)) stretched++;
    if (r.width > 220 && !vector && img.naturalWidth < r.width * 0.7) blurry++;
  }
  const count = (q) => document.querySelectorAll(q).length;
  const dated = [];
  if (count("marquee, blink")) dated.push("texte défilant");
  if (count("font")) dated.push("balises font");
  if (count("center")) dated.push("balises center");
  if (count("frameset, frame")) dated.push("cadres frameset");
  if (count("table table")) dated.push("mise en page en tableaux");
  if (count("body[bgcolor], td[bgcolor], table[bgcolor]")) dated.push("couleurs codées dans les tableaux");
  if (count('img[src$=".gif" i]') >= 5) dated.push("nombreuses images GIF");
  if (["comic sans ms", "papyrus"].some((f) => fonts[f] > 0)) dated.push("police fantaisie");

  const generic = [];
  const maker = (document.querySelector('meta[name="generator"]')?.content || "").toLowerCase();
  const source = root.outerHTML.slice(0, 1500000);
  if (/lovable|bolt\.new|v0\.dev|v0\.app/.test(maker + source.slice(0, 200000).toLowerCase())) generic.push("trace d'un générateur de sites IA");
  let violet = 0, clipped = 0, emoji = 0;
  for (const el of [...document.querySelectorAll("body *")].slice(0, 6000)) {
    const s = css(el);
    if (s.backgroundImage.includes("gradient") && visible(el)) {
      const found = (s.backgroundImage.match(/(rgba?|oklch|oklab|color)\([^)]*\)/g) || []).map(rgba).filter((c) => c[3] > 0.3).map(hue);
      if (found.filter((h) => h === 8 || h === 9).length >= 2 || (found.includes(9) && found.includes(7))) violet++;
      if (s.webkitBackgroundClip === "text") clipped++;
    }
    if (!el.children.length && /^\p{Extended_Pictographic}\uFE0F?$/u.test(el.textContent.trim())) emoji++;
  }
  if (violet >= 2) generic.push("dégradés violet et bleu");
  if (clipped) generic.push("titres en dégradé");
  if (emoji >= 4) generic.push("emojis utilisés comme icônes");

  const clip = [root, document.body].some((e) => e && /hidden|clip/.test(css(e).overflowX));
  return {
    chars, small, judged, faint, long, paragraphs, taps, tiny, crowd, images, stretched, blurry, dated, generic, smallText, faintText,
    overflow: phone && width <= 400 && !clip ? Math.max(0, root.scrollWidth - width) : 0,
    fonts: Object.entries(fonts).filter(([, n]) => n > chars * 0.02).map(([f]) => f),
    hues: Object.values(hues).filter((n) => n >= 3).length,
    html: source,
  };
}
