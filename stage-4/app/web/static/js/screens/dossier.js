// One dossier: its state and six fields, with refresh and reload.

import { call } from "../api.js";
import { dossierNotFound, el, loading, notice, sourceLink, testid } from "../dom.js";
import { FIELDS, FIELD_LABELS, STATUS_LABELS, domainPath, formatDate, formatTime, formatUnits,
         formatValue, kindLabel, normaliseDomain, plural, providerLabel,
         titleLabel } from "../format.js";
import { fieldIcon } from "../icons.js";
import { monogram } from "../identity.js";
import { latestReads } from "../reads.js";
import { retryableWrite, writeFeedback } from "../writes.js";

// While building, a read is issued this often, whether or not the last one has answered.
const POLL_MS = 1500;

// A stage-1 service, which a browser may still be reading while it is upgraded, sends none.
const candidatesOf = (field) => field.candidates ?? [];

// How well the six company facts are supported. Pages of one origin are one source.
function supportLine(fields) {
  const all = FIELDS.map((name) => fields[name]);
  const supported = all.filter((field) => field.status !== "unknown").length;
  const contested = all.filter((field) => field.status === "contested").length;
  if (!supported) return "No field is supported by evidence yet.";
  const corroborated = all.filter((field) => field.corroborated).length;
  return `${supported} of 6 fields supported · ${corroborated} backed by independent sources`
    + (contested ? ` · ${plural(contested, "field")} contested` : " · no disagreements");
}

// The independent sources behind the value, and since when there have been two or more.
function support(field) {
  if (!field.origins?.length) return null; // unknown, or an older service answering
  const since = field.corroborated_since
    ? `Two or more standing sources since ${formatTime(field.corroborated_since)}` : null;
  return el("div", { class: "support-by" },
    el("span", { class: `chip ${field.corroborated ? "chip-info" : "status-chip-unknown"}` },
      field.corroborated ? "Corroborated" : "Not corroborated"),
    el("span", { class: "small" },
      `${plural(field.origins.length, "independent source")}: ${field.origins.join(", ")}`),
    since ? el("span", { class: "muted small" }, since) : null);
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
function citation(entry, candidates, attributes = {}) {
  const candidate = candidates.find((c) => c.url === entry.url && c.excerpt === entry.excerpt);
  const about = [providerLabel(entry.provider)];
  if (candidate) {
    about.unshift(kindLabel(candidate.kind));
    about.push(candidate.published_at ? `published ${formatTime(candidate.published_at)}`
      : "no publication date");
  }
  return el("figure", { class: "citation", ...attributes },
    el("blockquote", {}, entry.excerpt),
    el("figcaption", {}, sourceLink(entry.url), el("span", { class: "muted" }, about.join(" · "))));
}

// Since when the sources say the value holds, and when this service first had it.
function dates(field) {
  const parts = [];
  if (field.true_from) parts.push(`Holds since ${formatDate(field.true_from)}`);
  if (field.learned_at) {
    parts.push(`${parts.length ? "first" : "First"} recorded ${formatTime(field.learned_at)}`);
  }
  return parts.length ? el("p", { class: "muted small dates" }, parts.join(" · ")) : null;
}

const statusChip = (status) =>
  el("span", { class: `chip status-chip-${status}` }, STATUS_LABELS[status]);

// The six test ids of the screen contract name company facts only, so this card has none.
function executivesCard(field) {
  const members = (field.value ?? []).map((member) => {
    const others = [...new Set(field.candidates
      .filter((c) => c.title === member.title && c.value !== member.name)
      .map((c) => c.value))];
    return el("div", { class: "member" },
      el("dt", {}, titleLabel(member.title)),
      el("dd", {}, member.name),
      others.length
        ? el("dd", { class: "disagreement" }, `Also reported: ${others.join("; ")}`) : null);
  });
  return el("section", { class: `card field full status-${field.status}` },
    el("header", {}, el("h2", {}, fieldIcon("executives"), "Executives"), statusChip(field.status)),
    members.length ? el("dl", { class: "members" }, ...members)
      : el("p", { class: "no-value" }, "No source names a finance, operations or technology chief."),
    dates(field),
    support(field),
    el("div", { class: "citations" },
      ...field.citations.map((entry) => citation(entry, field.candidates))));
}

// Like the executives card, outside the screen contract's test ids.
function investorsCard(field) {
  return el("section", { class: `card field full status-${field.status}` },
    el("header", {}, el("h2", {}, fieldIcon("investors"), "Investors"), statusChip(field.status)),
    field.value
      ? el("ul", { class: "investors" }, ...field.value.map((name) => el("li", {}, name)))
      : el("p", { class: "no-value" }, "No investor is confirmed by a company page, a filing or two independent sources."),
    dates(field),
    support(field),
    el("div", { class: "citations" },
      ...field.citations.map((entry) => citation(entry, field.candidates))));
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
      statusChip(field.status)),
    field.value === null
      ? el("p", { class: "no-value" }, "No source states this.")
      : testid(`field-value-${name}`, "p", { class: "value", "data-value": String(field.value) },
        formatValue(name, field.value)),
    field.status === "contested"
      ? testid(`field-contested-${name}`, "p", { class: "disagreement" },
        `Sources disagree. Also reported: ${others.join("; ")}`)
      : null,
    dates(field),
    support(field),
    testid(`field-citations-${name}`, "div", { class: "citations" },
      ...field.citations.map((entry, index) => citation(entry, candidatesOf(field),
        { "data-testid": `citation-${name}-${index + 1}`, "data-provider": entry.provider }))));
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
      content.replaceChildren(
        dossierNotFound(normaliseDomain(requested), "Research it from the list"));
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
    const { executives, investors } = dossier.fields; // absent while an older service answers
    content.replaceChildren(...[hero(dossier), stateNotice(dossier),
      ...FIELDS.map((name) => fieldCard(name, dossier.fields[name])),
      executives ? executivesCard(executives) : null,
      investors ? investorsCard(investors) : null].filter(Boolean));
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
