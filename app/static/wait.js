// While a poster or a website is being checked: a magnifier over the visitor's own poster (or a drawing of a
// website being built), which they can move, and advice to read. The check itself runs on the server.
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const TAU = Math.PI * 2;

function rounded(g, x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }

// A website being put together, piece by piece, at the address the visitor typed.
function website(g, W, H, wide, tall, t, address, colour) {
  const pop = (at) => { const p = Math.min(1, Math.max(0, (t % 9 - at) * 2.4)); return calm ? 1 : 1 - (1 - p) ** 3; };
  const leave = calm ? 1 : Math.min(1, (9 - t % 9) * 2);
  const w = wide * .88, h = tall * .78, x = (W - w) / 2, y = (H - h) / 2.6;
  g.fillStyle = "#fff"; rounded(g, x, y, w, h, 26);
  g.fillStyle = "#dfe6f7"; rounded(g, x, y, w, 74, [26, 26, 0, 0]);
  ["#ff4f83", "#ffc421", "#35d08a"].forEach((c, i) => { g.fillStyle = c; g.beginPath(); g.arc(x + 34 + i * 30, y + 37, 10, 0, TAU); g.fill(); });
  g.fillStyle = "#fff"; rounded(g, x + 130, y + 15, w - 165, 44, 22);
  g.fillStyle = "#1d1216"; g.font = "600 25px Figtree, sans-serif"; g.textBaseline = "middle"; g.direction = "ltr"; g.textAlign = "left";
  g.fillText(address.slice(0, 40), x + 154, y + 38, w - 215);
  const block = (at, bx, by, bw, bh, c, r = 16) => {
    const p = pop(at) * leave; if (!p) return;
    g.globalAlpha = p; g.fillStyle = c; rounded(g, x + bx, y + by + (1 - p) * 46, bw, bh, r); g.globalAlpha = 1;
  };
  const half = w * .46;
  block(.2, 40, 108, half - 40, 44, "#1d1216", 12); block(.5, 40, 166, half - 120, 44, "#1d1216", 12);
  block(.9, 40, 236, half - 60, 16, "#aab4cc", 8); block(1.05, 40, 264, half - 90, 16, "#aab4cc", 8);
  block(1.5, 40, 306, 190, 58, colour, 29);
  block(1.9, half + 30, 108, w - half - 70, 256, "#ffc421", 22);
  const p = pop(2.3) * leave;
  if (p) { g.globalAlpha = p; g.fillStyle = "#ff7a2b"; g.beginPath(); g.arc(x + half + w * .15, y + 236, 70 * p, 0, TAU); g.fill(); g.fillStyle = "#ff4f83"; rounded(g, x + half + w * .24, y + 215, w * .15 * p, 100, 18); g.globalAlpha = 1; }
  [0, 1, 2].forEach((i) => block(2.9 + i * .35, 40 + i * (w - 60) / 3, 402, (w - 60) / 3 - 20, h - 440, ["#c2d6ff", "#ffc4d5", "#dcf58f"][i], 20));
}

function start(dialog, form) {
  const stage = dialog.querySelector(".stage"), canvas = stage.querySelector("canvas"), g = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height, scene = document.createElement("canvas"), s = scene.getContext("2d");
  scene.width = W; scene.height = H;
  const style = getComputedStyle(dialog), ground = style.getPropertyValue("--hero"), colour = style.getPropertyValue("--a");
  const picture = form.picture, address = form.querySelector("[name=url]")?.value.trim() || "";
  const began = performance.now(), at = { x: W / 2, y: H / 2 }; let held = null, frame;

  const point = (event) => {
    // The canvas is cropped to fill the stage (object-fit: cover).
    const box = canvas.getBoundingClientRect(), k = Math.max(box.width / W, box.height / H);
    held = { x: (event.clientX - box.left - box.width / 2) / k + W / 2, y: (event.clientY - box.top - box.height / 2) / k + H / 2, until: performance.now() + 4000 };
    stage.classList.add("held");
  };
  canvas.onpointermove = canvas.onpointerdown = point;

  const draw = (now) => {
    const t = (now - began) / 1000;
    s.fillStyle = ground; s.fillRect(0, 0, W, H);
    // Only this part of the canvas shows on this screen.
    const box = canvas.getBoundingClientRect(), k = Math.max(box.width / W, box.height / H) || 1;
    const wide = Math.min(W, box.width / k), tall = Math.min(H, box.height / k);
    if (picture) {
      const zoom = Math.min(wide * .86 / picture.width, tall * .88 / picture.height), w = picture.width * zoom, h = picture.height * zoom;
      s.drawImage(picture, (W - w) / 2, (H - h) / 2, w, h);
    } else website(s, W, H, wide, tall, t, address, colour);
    if (held && now > held.until) held = null;
    const to = held || (calm ? at : { x: W / 2 + Math.sin(t * .9) * wide * .3, y: H / 2 + Math.sin(t * 1.37 + 1) * H * .27 });
    const ease = held ? .35 : .06;
    at.x += (to.x - at.x) * ease; at.y += (to.y - at.y) * ease;

    g.drawImage(scene, 0, 0);
    const R = 132, Z = 1.9;
    // Handle, then the enlarged piece, then the ring and a reflection.
    g.save(); g.translate(at.x, at.y); g.rotate(.72);
    g.fillStyle = "#e9b872"; g.fillRect(R + 4, -15, 34, 30);
    g.fillStyle = "#2c1a16"; g.beginPath(); g.roundRect(R + 32, -25, 150, 50, 25); g.fill();
    g.restore();
    g.save(); g.beginPath(); g.arc(at.x, at.y, R, 0, TAU); g.clip();
    g.fillStyle = ground; g.fillRect(at.x - R, at.y - R, R * 2, R * 2);
    g.drawImage(scene, at.x - R / Z, at.y - R / Z, R * 2 / Z, R * 2 / Z, at.x - R, at.y - R, R * 2, R * 2);
    g.restore();
    const ring = g.createLinearGradient(at.x - R, at.y - R, at.x + R, at.y + R);
    ring.addColorStop(0, "#ffb04d"); ring.addColorStop(.5, "#ff6a1f"); ring.addColorStop(1, "#c93f05");
    g.strokeStyle = ring; g.lineWidth = 26; g.beginPath(); g.arc(at.x, at.y, R, 0, TAU); g.stroke();
    g.lineCap = "round"; g.strokeStyle = "rgba(255,255,255,.75)"; g.lineWidth = 7; g.beginPath(); g.arc(at.x, at.y, R + 3, 3.7, 4.6); g.stroke();
    frame = requestAnimationFrame(draw);
  };
  frame = requestAnimationFrame(draw);

  const lines = [...dialog.querySelectorAll("[data-lines]")].map((el) => ({ el, all: JSON.parse(el.dataset.lines), n: 0 }));
  const turn = (line) => {
    line.n = (line.n + 1) % line.all.length; line.el.textContent = line.all[line.n];
    line.el.classList.remove("swap"); void line.el.offsetWidth; line.el.classList.add("swap");
  };
  const [watching, tip] = lines;
  let clock = setInterval(() => turn(watching), 4500), reading = setInterval(() => turn(tip), 12000);
  dialog.querySelector("[data-next]").onclick = () => { turn(tip); clearInterval(reading); reading = setInterval(() => turn(tip), 12000); };
  return () => { cancelAnimationFrame(frame); clearInterval(clock); clearInterval(reading); stage.classList.remove("held"); };
}

document.querySelectorAll("form[data-wait]").forEach((form) => {
  const dialog = document.getElementById(form.dataset.wait);
  let stop = () => {}, request;
  const close = () => { stop(); stop = () => {}; if (dialog.open) dialog.close(); };
  const complain = (text) => {
    close();
    let error = form.querySelector(".error");
    if (!error) { error = document.createElement("p"); error.className = "error"; error.setAttribute("role", "alert"); (form.querySelector(".address") || form.querySelector(".drop") || form.querySelector("#url")).after(error); }
    error.textContent = text;
  };
  dialog.querySelector("[data-cancel]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("close", () => { request?.abort(); stop(); stop = () => {}; });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (dialog.open) return;
    const mine = request = new AbortController();
    dialog.showModal(); stop = start(dialog, form);
    try {
      const answer = await fetch(form.action, { method: "POST", body: new FormData(form), signal: mine.signal });
      if (new URL(answer.url).pathname.startsWith("/rapport/")) { location.href = answer.url; return; }
      const page = new DOMParser().parseFromString(await answer.text(), "text/html");
      complain(page.querySelector(".error")?.textContent || say.cut);
    } catch { if (!mine.signal.aborted) complain(say.cut); }
  });
  // Coming back from the report: the page may be restored as it was, with the wait still open.
  addEventListener("pageshow", (event) => { if (event.persisted) close(); });
});
