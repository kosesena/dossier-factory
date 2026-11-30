// Every candidate of every field of one dossier, in the order the selection rule ranks them.

import { call } from "../api.js";
import { el, loading, notice, sourceLink, testid } from "../dom.js";
import { FIELDS, FIELD_LABELS, STATUS_LABELS, domainPath, formatTime, formatValue, kindLabel,
         normaliseDomain, plural, providerLabel } from "../format.js";
import { fieldIcon } from "../icons.js";
import { monogram } from "../identity.js";

function candidate(domain, legalName, field, entry, number) {
  const published = entry.published_at ? `Published ${formatTime(entry.published_at)}`
    : "No publication date";
  return testid(`candidate-${field}-${number}`, "article", {
    class: `row candidate ${entry.selected ? "selected" : ""}`,
    "data-value": String(entry.value), "data-provider": entry.provider,
    "data-kind": entry.kind ?? "", "data-url": entry.url,
    "data-published-at": entry.published_at ?? "", "data-selected": String(entry.selected),
  },
  monogram(domain, legalName),
  el("div", { class: "row-main" },
    el("strong", { class: "candidate-value" }, formatValue(field, entry.value)),
    el("blockquote", {}, entry.excerpt),
    sourceLink(entry.url),
    el("span", { class: "muted small" },
      `${published} · Retrieved ${formatTime(entry.retrieved_at)}`)),
  el("span", { class: "chips" },
    el("span", { class: `chip ${entry.selected ? "chip-selected" : ""}` },
      entry.selected ? "Selected" : "Not selected"),
    el("span", { class: "chip chip-info" }, kindLabel(entry.kind)),
    el("span", { class: "chip chip-info" }, `via ${providerLabel(entry.provider)}`)));
}

function fieldSection(dossier, field) {
  const { status, candidates } = dossier.fields[field];
  const legalName = dossier.fields.legal_name.value;
  return el("section", { class: "card half" },
    el("header", {},
      el("h2", {}, fieldIcon(field), FIELD_LABELS[field]),
      el("span", { class: "chips" },
        el("span", { class: "muted small" }, plural(candidates.length, "candidate")),
        el("span", { class: `chip status-chip-${status}` }, STATUS_LABELS[status]))),
    testid(`evidence-${field}`, "div", { class: "candidates" },
      ...(candidates.length
        ? candidates.map((entry, index) =>
          candidate(dossier.domain, legalName, field, entry, index + 1))
        : [testid(`evidence-empty-${field}`, "p", { class: "no-value" },
          "No source states this.")])));
}

export async function evidenceScreen(screen, requested) {
  screen.replaceChildren(el("div", { class: "bento" }, loading("Loading the evidence…")));
  const result = await call("GET", `/dossiers/${encodeURIComponent(requested)}`);
  if (result.outcome !== "ok") {
    const missing = result.status === 404 || result.status === 422;
    screen.replaceChildren(missing
      ? testid("dossier-not-found", "div", { class: "card empty" },
        el("strong", {}, "No dossier for this domain"),
        el("span", { class: "muted" }, normaliseDomain(requested)),
        el("a", { class: "button primary", href: "/" }, "Back to the list"))
      : notice("error", "The evidence could not be loaded", null,
        el("button", { type: "button", class: "button",
                       onclick: () => evidenceScreen(screen, requested) }, "Try again")));
    return;
  }
  const dossier = result.data;
  const legalName = dossier.fields.legal_name.value;
  screen.replaceChildren(
    el("div", { class: "actions" },
      el("a", { href: domainPath(dossier.domain) }, "← Back to the dossier")),
    el("div", { class: "bento" },
      el("section", { class: "card hero full identity" },
        monogram(dossier.domain, legalName, "large"),
        el("div", { class: "identity-text" },
          el("p", { class: "eyebrow" }, "Evidence"),
          el("h1", {}, legalName ?? dossier.domain),
          el("p", { class: "muted" }, dossier.domain),
          el("p", { class: "support" }, dossier.state === "building"
            ? "Research is running. This page shows the last completed research; reload to update."
            : "Candidates are listed in the order they are ranked; the first is selected."))),
      ...FIELDS.map((field) => fieldSection(dossier, field))));
}
