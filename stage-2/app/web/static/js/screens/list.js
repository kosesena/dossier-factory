// The dossier list, its search, and the form that researches a domain.

import { call, listDossiers } from "../api.js";
import { el, emptyState, loading, notice, testid } from "../dom.js";
import { domainPath, formatTime, formatUnits } from "../format.js";
import { monogram } from "../identity.js";
import { latestReads } from "../reads.js";
import { retryableWrite, writeFeedback } from "../writes.js";

const STATE_LABELS = { building: "Building", ready: "Ready", failed: "Failed" };

function item(dossier) {
  const { domain, legal_name: legalName, state } = dossier;
  const researched = dossier.researched_at
    ? `Researched ${formatTime(dossier.researched_at)}` : "Not yet researched";
  return testid(`dossier-item-${domain}`, "a",
    { class: "row card", href: domainPath(domain), "data-state": state },
    monogram(domain, legalName),
    el("span", { class: "row-main" },
      el("strong", {}, legalName ?? domain),
      el("span", { class: "muted" }, legalName ? domain : "Legal name not known"),
      el("span", { class: "muted small" }, `${researched} · ${formatUnits(dossier.spent_units)} spent`)),
    el("span", { class: "chips" }, el("span", { class: `chip state-${state}` }, STATE_LABELS[state])));
}

function researchCard() {
  const input = testid("research-domain", "input", {
    id: "research-domain", type: "text", placeholder: "acme-robotics.test",
    autocomplete: "off", autocapitalize: "none", spellcheck: "false" });
  const button = testid("research-submit", "button", { type: "submit", class: "button primary" },
    "Research");
  const slot = el("div", { "aria-live": "polite" });
  const feedback = writeFeedback(slot, "research");
  const research = retryableWrite(call);

  async function submit(event) {
    event.preventDefault();
    button.disabled = true;
    button.textContent = "Sending…";
    const result = await research("/dossiers", { domain: input.value });
    button.disabled = false;
    button.textContent = "Research";
    if (result.outcome === "ok") {
      feedback.clear();
      location.assign(domainPath(result.data.domain));
    } else if (result.outcome === "refused") {
      feedback.refused(result.message);
    } else {
      feedback.uncertain("Research");
    }
  }

  return el("section", { class: "card hero full" },
    el("h1", {}, "Research a company"),
    el("p", { class: "muted" }, "Enter its web domain. A new dossier is built from what sources say."),
    el("form", { class: "inline-form", novalidate: true, onsubmit: submit },
      el("div", { class: "control grow" }, el("label", { for: "research-domain" }, "Company domain"), input),
      button),
    slot);
}

export function listScreen(screen) {
  const search = testid("dossier-search", "input", {
    id: "dossier-search", type: "search", placeholder: "Domain or legal name", autocomplete: "off" });
  const results = el("div", { class: "full" }, loading("Loading dossiers…"));
  const problem = el("div", { class: "full", "aria-live": "polite" });

  const reads = latestReads(
    async () => {
      const q = search.value;
      return { ...(await listDossiers(q)), q };
    },
    (result) => {
      problem.replaceChildren();
      if (result.data.length) {
        results.replaceChildren(testid("dossier-list", "div", { class: "list" },
          ...result.data.map(item)));
      } else {
        results.replaceChildren(emptyState("empty-dossiers",
          result.q ? "No dossier matches that search" : "No dossiers yet",
          result.q ? "Try part of a domain or legal name."
            : "Research a domain above to create the first one.",
          el("strong", {}, "What a dossier holds"),
          el("span", {}, "Six facts about a company, each with the sentences that support it and where they came from.")));
      }
    },
    () => problem.replaceChildren(notice("error", "The list could not be loaded", null,
      el("button", { type: "button", class: "button", onclick: () => reads.read() }, "Try again"))),
  );
  search.addEventListener("input", () => reads.read());

  screen.replaceChildren(el("div", { class: "bento" },
    researchCard(),
    el("div", { class: "full toolbar" }, el("h2", {}, "Dossiers"),
      el("div", { class: "control" }, el("label", { for: "dossier-search" }, "Search dossiers"), search)),
    problem, results));
  reads.read();
}
