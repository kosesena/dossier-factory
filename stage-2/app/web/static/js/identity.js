// A company's visual identity, drawn here: initials on a colour fixed by its domain.

import { el } from "./dom.js";

const COLOURS = 8; // .mono-0 to .mono-7 in styles.css
const LEGAL_SUFFIX = /[,\s]+(inc|corp|llc|llp|ltd|limited|plc|gmbh|ag|kg|se|as|asa|ab|oy|oyj)\.?$/i;

function initials(domain, legalName) {
  const name = legalName ? legalName.replace(LEGAL_SUFFIX, "") : domain.split(".")[0];
  const words = name.split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  return words.slice(0, 2).map((word) => [...word][0]).join("").toUpperCase() || "?";
}

function colourIndex(domain) {
  let hash = 0;
  for (const character of domain) hash = (hash * 31 + character.codePointAt(0)) % 100003;
  return hash % COLOURS;
}

export function monogram(domain, legalName, size = "") {
  return el("span", { class: `monogram mono-${colourIndex(domain)} ${size}`,
                      "aria-hidden": "true" }, initials(domain, legalName));
}
