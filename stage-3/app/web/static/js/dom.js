// Building elements. Text is only ever set as text, so provider content cannot inject markup.

export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value === null || value === undefined || value === false) continue;
    if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
    else node.setAttribute(name, value === true ? "" : value);
  }
  node.append(...children.flat().filter((child) => child !== null && child !== false));
  return node;
}

export const testid = (id, tag, attributes = {}, ...children) =>
  el(tag, { "data-testid": id, ...attributes }, ...children);

// A link to a source page. Only web addresses become clickable.
export function sourceLink(url) {
  const safe = /^https?:/i.test(url);
  return el("a", { class: "source", href: safe ? url : null, rel: "noreferrer noopener",
                   target: "_blank" }, url);
}

export function notice(kind, title, detail, ...actions) {
  return el("div", { class: `notice notice-${kind}` },
    el("strong", {}, title), detail ? el("span", {}, detail) : null, ...actions);
}

// An empty or missing state as two cards: what happened, and what to do or know next.
export function emptyState(id, title, detail, ...aside) {
  return el("div", { class: "bento full" },
    testid(id, "div", { class: "card half empty" },
      el("strong", {}, title), el("span", { class: "muted" }, detail)),
    el("aside", { class: "card half empty aside" }, ...aside));
}

export function dossierNotFound(domain, linkLabel) {
  return emptyState("dossier-not-found", "No dossier for this domain", domain,
    el("strong", {}, "What next?"),
    el("a", { class: "button primary", href: "/" }, linkLabel));
}

export function loading(label) {
  return el("div", { class: "card full loading", role: "status" },
    el("span", { class: "spinner", "aria-hidden": "true" }), label);
}
