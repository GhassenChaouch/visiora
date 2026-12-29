// The words of this page, in the visitor's language.
const say = JSON.parse(document.body.dataset.text);
document.querySelectorAll("form[data-busy]:not([data-wait])").forEach((form) => {
  const button = form.querySelector("button"), label = button.textContent;
  form.addEventListener("submit", () => {
    button.disabled = true; button.textContent = form.dataset.busy; form.classList.add("busy");
  });
  // The browser may restore this page from memory when the visitor goes back.
  addEventListener("pageshow", () => { button.disabled = false; button.textContent = label; form.classList.remove("busy"); });
});
document.querySelectorAll("[data-copy]").forEach((button) => {
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(document.getElementById(button.dataset.copy).textContent);
      button.textContent = "Copié";
    } catch { button.textContent = "Copie impossible"; }
    setTimeout(() => { button.textContent = "Copier"; }, 1800);
  });
});
// Without JavaScript the same links lead to the contact form on the page.
document.querySelectorAll("[data-dialog]").forEach((link) => {
  link.addEventListener("click", (event) => { event.preventDefault(); document.getElementById(link.dataset.dialog).showModal(); });
});
document.querySelectorAll("dialog:not(.wait)").forEach((dialog) => {
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  if ("show" in dialog.dataset) dialog.showModal();
});
// Show the chosen poster before it is sent. A canvas, because the page's security rules block temporary image addresses.
document.querySelectorAll("[data-drop]").forEach((box) => {
  const input = box.querySelector("input"), said = box.querySelector(".picked"), canvas = box.querySelector("canvas"), label = box.querySelector("label");
  const rule = said.textContent, ask = label.textContent;
  box.classList.add("on");
  for (const [type, on] of [["dragenter", true], ["dragleave", false], ["drop", false]]) input.addEventListener(type, () => box.classList.toggle("over", on));
  const show = async () => {
    const file = input.files[0], heavy = file && file.size > 10 * 1024 * 1024;
    input.setCustomValidity(heavy ? say.heavy : "");
    said.classList.toggle("bad", Boolean(heavy));
    said.textContent = !file ? rule : heavy ? say.heavy : file.name;
    label.textContent = file ? say.change : ask;
    canvas.hidden = true; box.classList.remove("filled"); input.form.picture = null;
    if (!file || heavy) return;
    try {
      const image = input.form.picture = await createImageBitmap(file), zoom = 400 / Math.max(image.width, image.height);
      canvas.width = image.width * zoom; canvas.height = image.height * zoom;
      canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
      canvas.hidden = false; box.classList.add("filled");
    } catch { /* The server explains what is wrong with the file. */ }
  };
  input.addEventListener("change", show);
  addEventListener("pageshow", show);
});
document.querySelectorAll("[data-progress]").forEach((text) => {
  const form = text.closest("form"), questions = [...form.querySelectorAll("fieldset")];
  const count = () => {
    const done = questions.filter((q) => q.querySelector(":checked")).length;
    text.textContent = say.progress.replace("{done}", done).replace("{all}", questions.length);
    text.style.setProperty("--done", done / questions.length);
  };
  form.addEventListener("change", count);
  addEventListener("pageshow", count);
});
// Changing the language must not lose the answers already given to the questions.
document.querySelectorAll("[data-lang]").forEach((link) => {
  link.addEventListener("click", () => {
    const given = document.querySelectorAll(".quiz fieldset :checked");
    const to = new URL(link.href);
    given.forEach((answer) => to.searchParams.set(answer.name, answer.value));
    link.href = to;
  });
});
// Dark or light, at once and remembered. Without JavaScript the same link reloads the page.
document.querySelectorAll("[data-theme-switch]").forEach((link) => {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    const root = document.documentElement, now = root.dataset.theme === "dark" ? "light" : "dark", other = now === "dark" ? "light" : "dark";
    root.dataset.theme = now;
    document.cookie = `theme=${now}; path=/; max-age=31536000; samesite=lax`;
    link.setAttribute("aria-label", link.dataset[other]);
    link.href = link.href.replace(/theme=\w+/, `theme=${other}`);
  });
});
// The language of the page in front of the visitor is the one that counts, even if another tab was opened in another language.
if (document.querySelector(".langs:not([data-page-only])")) {
  const speak = () => { if (!document.hidden) document.cookie = `langue=${say.code}; path=/; max-age=31536000; samesite=lax`; };
  for (const [on, type] of [[window, "pageshow"], [window, "focus"], [document, "visibilitychange"]]) on.addEventListener(type, speak);
}
// The browser's own messages follow the browser's language. Ours follow the page.
document.querySelectorAll("main form").forEach((form) => {
  form.addEventListener("invalid", ({ target }) => {
    if (target.validity.customError) return;
    const kind = target.validity.valueMissing ? { file: say.image, radio: say.answer, checkbox: say.consent }[target.type] || say.fill : say.contact;
    target.setCustomValidity(kind);
  }, true);
  const clear = () => [...form.elements].forEach((field) => { if (field.type !== "file") field.setCustomValidity?.(""); });
  form.addEventListener("input", clear); form.addEventListener("change", clear);
});
