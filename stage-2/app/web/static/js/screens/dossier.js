// One dossier: its state and six fields, with refresh and reload.

import { call } from "../api.js";
import { el, loading, notice, sourceLink, testid } from "../dom.js";
import { FIELDS, FIELD_LABELS, STATUS_LABELS, domainPath, formatTime, formatUnits, formatValue,
         kindLabel, normaliseDomain, plural, providerLabel } from "../format.js";
import { fieldIcon } from "../icons.js";
import { monogram } from "../identity.js";
import { latestReads } from "../reads.js";
import { retryableWrite, writeFeedback } from "../writes.js";

// While building, a read is issued this often, whether or not the last one has answered.
const POLL_MS = 1500;

// A stage-1 service, which a browser may still be reading while it is upgraded, sends none.
const candidatesOf = (field) => field.candidates ?? [];

function supportLine(fields) {
  const all = Object.values(fields);
  const supported = all.filter((field) => field.status !== "unknown").length;
  const sources = new Set(all.flatMap((field) =>
    [...candidatesOf(field), ...field.citations].map((entry) => entry.url))).size;
  const contested = all.filter((field) => field.status === "contested").length;
  if (!supported) return "No field is supported by evidence yet.";
  return `${supported} of 6 fields supported by ${plural(sources, "source page")}`
    + (contested ? ` · ${plural(contested, "field")} contested` : " · no disagreements");
}

function hero(dossier) {
  const legalName = dossier.fields.legal_name.value;
  return el("section", { class: "card hero full identity" },
    monogram(dossier.domain, legalName, "large"),
    el("div", { class: "identity-text" },
      el("h1", {}, legalName ?? dossier.domain),
      testid("dossier-domain", "p", { class: "muted" }, dossier.domain),
      el("p", { class: "support" }, supportLine(dossier.fields))),
    el("dl", { class: "facts" },
      el("div", {}, el("dt", {}, "State"), el("dd", {},
        testid("dossier-state", "span", { class: `chip state-${dossier.state}` }, dossier.state))),
      el("div", {}, el("dt", {}, "Spent"), el("dd", {},
        testid("dossier-spent", "span", { "data-units": String(dossier.spent_units) },
          formatUnits(dossier.spent_units)))),
      dossier.researched_at
        ? el("div", {}, el("dt", {}, "Researched"), el("dd", {},
          testid("dossier-researched-at", "time", { datetime: dossier.researched_at },
            formatTime(dossier.researched_at))))
        : null));
}

function stateNotice(dossier) {
  if (dossier.state === "building") {
    return el("div", { class: "full notice notice-building", role: "status" },
      el("span", { class: "spinner", "aria-hidden": "true" }),
      el("span", {}, dossier.researched_at
        ? "Researching again. The values below are from the last completed research."
        : "Researching. Values appear here when the research finishes."));
  }
  if (dossier.state === "failed") {
    return el("div", { class: "full" }, notice("error", "The latest research failed",
      dossier.researched_at ? "The values below are from the last completed research."
        : "No source could be reached. Refresh to try again."));
  }
  return null;
}

// What each cited page is, taken from the candidate the citation comes from.
function citation(field, entry, number, candidates) {
  const candidate = candidates.find((c) => c.url === entry.url && c.excerpt === entry.excerpt);
  const about = [providerLabel(entry.provider)];
  if (candidate) {
    about.unshift(kindLabel(candidate.kind));
    about.push(candidate.published_at ? `published ${formatTime(candidate.published_at)}`
      : "no publication date");
  }
  return testid(`citation-${field}-${number}`, "figure",
    { class: "citation", "data-provider": entry.provider },
    el("blockquote", {}, entry.excerpt),
    el("figcaption", {}, sourceLink(entry.url), el("span", { class: "muted" }, about.join(" · "))));
}

function fieldCard(name, field) {
  const others = [...new Set(candidatesOf(field).filter((c) => c.value !== field.value)
    .map((c) => formatValue(name, c.value)))];
  const prominent = name === "legal_name" || name === "hq_city";
  return testid(`field-${name}`, "section",
    { class: `card field status-${field.status} ${prominent ? "half prominent" : "quarter"}`,
      "data-status": field.status },
    el("header", {},
      el("h2", {}, fieldIcon(name), FIELD_LABELS[name]),
      el("span", { class: `chip status-chip-${field.status}` }, STATUS_LABELS[field.status])),
    field.value === null
      ? el("p", { class: "no-value" }, "No source states this.")
      : testid(`field-value-${name}`, "p", { class: "value", "data-value": String(field.value) },
        formatValue(name, field.value)),
    field.status === "contested"
      ? testid(`field-contested-${name}`, "p", { class: "disagreement" },
        `Sources disagree. Also reported: ${others.join("; ")}`)
      : null,
    testid(`field-citations-${name}`, "div", { class: "citations" },
      ...field.citations.map((entry, index) =>
        citation(name, entry, index + 1, candidatesOf(field)))));
}

export function dossierScreen(screen, requested) {
  const path = `/dossiers/${encodeURIComponent(requested)}`;
  const content = el("div", { class: "bento", "aria-live": "polite" }, loading("Loading the dossier…"));
  const problem = el("div", {});
  const done = el("div", { role: "status" });
  const feedbackSlot = el("div", { "aria-live": "polite" });
  const feedback = writeFeedback(feedbackSlot, "refresh");
  const refresh = retryableWrite(call);
  let shown = null;
  let timer = null;
  let awaitingRefresh = false;

  const evidenceLink = testid("dossier-evidence-link", "a",
    { class: "button", href: `${path}/evidence`, hidden: true }, "All evidence");
  const refreshButton = testid("dossier-refresh", "button",
    { type: "button", class: "button primary", hidden: true, onclick: sendRefresh },
    "Refresh research");
  const reloadButton = testid("dossier-reload", "button",
    { type: "button", class: "button", onclick: () => reads.read() }, "Reload");

  function poll(wanted) {
    if (wanted && !timer) timer = setInterval(() => reads.read(), POLL_MS);
    if (!wanted && timer) {
      clearInterval(timer);
      timer = null;
    }
  }

  function render(result) {
    problem.replaceChildren();
    if (result.outcome !== "ok") {
      shown = null;
      poll(false);
      evidenceLink.hidden = refreshButton.hidden = true;
      content.replaceChildren(testid("dossier-not-found", "div", { class: "card full empty" },
        el("strong", {}, "No dossier for this domain"),
        el("span", { class: "muted" }, normaliseDomain(requested)),
        el("a", { class: "button primary", href: "/" }, "Research it from the list")));
      return;
    }
    const dossier = result.data;
    poll(dossier.state === "building");
    if (awaitingRefresh && dossier.state !== "building") {
      awaitingRefresh = false;
      done.replaceChildren(...(dossier.state === "ready"
        ? [notice("success", "Research updated", "The dossier shows the latest results.")] : []));
    }
    evidenceLink.hidden = refreshButton.hidden = false;
    evidenceLink.href = domainPath(dossier.domain, "/evidence");
    // Redrawing only on change keeps the reader's place while polling.
    const snapshot = JSON.stringify(dossier);
    if (snapshot === shown) return;
    shown = snapshot;
    content.replaceChildren(...[hero(dossier), stateNotice(dossier),
      ...FIELDS.map((name) => fieldCard(name, dossier.fields[name]))].filter(Boolean));
  }

  const reads = latestReads(() => call("GET", path), render, () => {
    problem.replaceChildren(notice("error", "The dossier could not be loaded",
      "What you see may be out of date. Use Reload to try again."));
    if (!shown) content.replaceChildren();
  });

  async function sendRefresh() {
    refreshButton.disabled = true;
    done.replaceChildren();
    const result = await refresh(`${path}/refresh`);
    refreshButton.disabled = false;
    if (result.outcome === "ok") {
      feedback.clear();
      done.replaceChildren(notice("success", "Refresh accepted", "Reading the new state…"));
      awaitingRefresh = true;
      // Reads issued before the refresh was accepted show the dossier as it was.
      reads.discardPending();
      poll(true);
      reads.read();
    } else if (result.outcome === "refused") {
      feedback.refused(result.message);
    } else {
      feedback.uncertain("Refresh research");
    }
  }

  screen.replaceChildren(
    el("div", { class: "actions" }, el("a", { href: "/" }, "← All dossiers"),
      el("span", { class: "grow" }), evidenceLink, reloadButton, refreshButton),
    feedbackSlot, done, problem, content);
  reads.read();
}
