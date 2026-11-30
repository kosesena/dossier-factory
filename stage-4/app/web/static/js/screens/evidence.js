// Every candidate of every field of one dossier, in the order the selection rule ranks them.

import { call } from "../api.js";
import { dossierNotFound, el, loading, notice, sourceLink, testid } from "../dom.js";
import { FIELDS, FIELD_LABELS, STATUS_LABELS, domainPath, formatDate, formatTime, formatValue,
         kindLabel, normaliseDomain, plural, providerLabel, titleLabel } from "../format.js";
import { fieldIcon } from "../icons.js";
import { monogram } from "../identity.js";

function candidate(domain, legalName, value, entry, attributes = {}) {
  const times = [entry.published_at ? `Published ${formatTime(entry.published_at)}`
    : "No publication date", `Retrieved ${formatTime(entry.retrieved_at)}`];
  if (entry.true_from) times.push(`Holds since ${formatDate(entry.true_from)}`);
  if (entry.learned_at) times.push(`First recorded ${formatTime(entry.learned_at)}`);
  if (entry.origin) times.unshift(`Source of origin: ${entry.origin}`);
  return el("article", { class: `row candidate ${entry.selected ? "selected" : ""}`, ...attributes },
  monogram(domain, legalName),
  el("div", { class: "row-main" },
    el("strong", { class: "candidate-value" }, value),
    el("blockquote", {}, entry.excerpt),
    sourceLink(entry.url),
    el("span", { class: "muted small" }, times.join(" · "))),
  el("span", { class: "chips" },
    el("span", { class: `chip ${entry.selected ? "chip-selected" : ""}` },
      entry.selected ? "Selected" : "Not selected"),
    el("span", { class: "chip chip-info" }, kindLabel(entry.kind)),
    el("span", { class: "chip chip-info" }, `via ${providerLabel(entry.provider)}`)));
}

// The data attributes by which the screen contract reads a company fact's candidate.
function contract(field, entry, number) {
  return {
    "data-testid": `candidate-${field}-${number}`,
    "data-value": String(entry.value), "data-provider": entry.provider,
    "data-kind": entry.kind ?? "", "data-url": entry.url,
    "data-published-at": entry.published_at ?? "", "data-selected": String(entry.selected),
  };
}

function section(icon, title, { status, candidates }, list, width = "half") {
  return el("section", { class: `card ${width}` },
    el("header", {},
      el("h2", {}, fieldIcon(icon), title),
      el("span", { class: "chips" },
        el("span", { class: "muted small" }, plural(candidates.length, "candidate")),
        el("span", { class: `chip status-chip-${status}` }, STATUS_LABELS[status]))),
    list);
}

function fieldSection(dossier, field) {
  const result = dossier.fields[field];
  const legalName = dossier.fields.legal_name.value;
  return section(field, FIELD_LABELS[field], result,
    testid(`evidence-${field}`, "div", { class: "candidates" },
      ...(result.candidates.length
        ? result.candidates.map((entry, index) => candidate(dossier.domain, legalName,
          formatValue(field, entry.value), entry, contract(field, entry, index + 1)))
        : [testid(`evidence-empty-${field}`, "p", { class: "no-value" },
          "No source states this.")])));
}

// Executives and investors: lists of people or firms, outside the screen contract.
function memberSection(dossier, name, title, describe) {
  const result = dossier.fields[name];
  const legalName = dossier.fields.legal_name.value;
  return section(name, title, result,
    el("div", { class: "candidates" },
      ...(result.candidates.length
        ? result.candidates.map((entry) => candidate(dossier.domain, legalName,
          describe(entry), entry))
        : [el("p", { class: "no-value" }, "No source names one.")])), "full");
}

export async function evidenceScreen(screen, requested) {
  screen.replaceChildren(el("div", { class: "bento" }, loading("Loading the evidence…")));
  const result = await call("GET", `/dossiers/${encodeURIComponent(requested)}`);
  if (result.outcome !== "ok") {
    const missing = result.status === 404 || result.status === 422;
    screen.replaceChildren(missing
      ? dossierNotFound(normaliseDomain(requested), "Back to the list")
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
      ...FIELDS.map((field) => fieldSection(dossier, field)),
      dossier.fields.executives ? memberSection(dossier, "executives", "Executives",
        (entry) => `${titleLabel(entry.title)}: ${entry.value}`) : null,
      dossier.fields.investors ? memberSection(dossier, "investors", "Investors",
        (entry) => entry.value) : null));
}
