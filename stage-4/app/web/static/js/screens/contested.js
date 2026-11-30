// Every contested field of every dossier.

import { call, listDossiers } from "../api.js";
import { el, emptyState, loading, notice, testid } from "../dom.js";
import { FIELDS, FIELD_LABELS, domainPath, formatValue, plural } from "../format.js";
import { fieldIcon } from "../icons.js";
import { monogram } from "../identity.js";

const PARALLEL_READS = 8;

// The list says nothing about disagreement, so each researched dossier is read.
async function readAll(summaries) {
  const results = new Array(summaries.length);
  let next = 0;
  async function worker() {
    while (next < summaries.length) {
      const index = next++;
      results[index] = await call("GET", domainPath(summaries[index].domain));
    }
  }
  await Promise.all(Array.from({ length: PARALLEL_READS }, worker));
  return results;
}

function item(dossier, field) {
  const { value, candidates } = dossier.fields[field];
  const values = [...new Set(candidates.map((entry) => entry.value))];
  return testid(`contested-item-${dossier.domain}-${field}`, "a",
    { class: "row card", href: domainPath(dossier.domain, "/evidence"), "data-value": String(value) },
    monogram(dossier.domain, dossier.fields.legal_name.value),
    el("span", { class: "row-main" },
      el("strong", {}, dossier.domain),
      el("span", { class: "field-name" }, fieldIcon(field), FIELD_LABELS[field],
        el("code", {}, field)),
      el("span", { class: "values" }, ...values.map((other) =>
        el("span", { class: `chip ${other === value ? "chip-selected" : "status-chip-contested"}` },
          other === value ? `Selected: ${formatValue(field, other)}` : formatValue(field, other))))),
    el("span", { class: "chips" },
      el("span", { class: "chip status-chip-contested" }, `Contested · ${plural(values.length, "value")}`)));
}

export async function contestedScreen(screen) {
  const body = el("div", { class: "full" }, loading("Looking for disagreements…"));
  screen.replaceChildren(el("div", { class: "bento" },
    el("section", { class: "card hero full" },
      el("h1", {}, "Contested fields"),
      el("p", { class: "muted" }, "Fields where sources report different values. Open one to compare the evidence.")),
    body));
  const list = await listDossiers();
  const reads = list.outcome === "ok"
    ? await readAll(list.data.filter((summary) => summary.researched_at)) : [list];
  if (reads.some((result) => result.outcome !== "ok")) {
    body.replaceChildren(notice("error", "The contested fields could not be loaded", null,
      el("button", { type: "button", class: "button", onclick: () => contestedScreen(screen) },
        "Try again")));
    return;
  }
  const items = reads.flatMap(({ data }) =>
    FIELDS.filter((field) => data.fields[field].status === "contested")
      .map((field) => item(data, field)));
  body.replaceChildren(items.length
    ? testid("contested-list", "div", { class: "list" }, ...items)
    : emptyState("empty-contested", "Nothing is contested",
      "Where dossiers have evidence, their sources agree.",
      el("strong", {}, "When does a field appear here?"),
      el("span", {}, "When its sources report two or more different values."),
      el("a", { class: "button", href: "/" }, "See all dossiers")));
}
