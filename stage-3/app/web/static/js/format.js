// How domains, values, labels and times are written for people.

export const FIELDS = ["legal_name", "hq_city", "ceo", "founded_year", "headcount_range",
                       "funding_total"];

export const FIELD_LABELS = {
  legal_name: "Legal name", hq_city: "Headquarters", ceo: "Chief executive",
  founded_year: "Founded", headcount_range: "Headcount", funding_total: "Total funding",
};

const TITLE_LABELS = {
  cfo: "Chief financial officer", coo: "Chief operating officer",
  cto: "Chief technology officer",
};

export const titleLabel = (title) => TITLE_LABELS[title] ?? title;

export const STATUS_LABELS = { known: "Known", contested: "Contested", unknown: "Unknown" };

const KIND_LABELS = {
  own: "Company's own site", filing: "Filing registry", news: "News report",
  aggregator: "Aggregator",
};

const PROVIDER_LABELS = {
  nimble: "Nimble", tavily: "Tavily", kernel: "Kernel", browserbase: "Browserbase",
};

export const kindLabel = (kind) => KIND_LABELS[kind] ?? "Kind not recorded";
export const providerLabel = (provider) => PROVIDER_LABELS[provider] ?? provider;

export function formatValue(field, value) {
  if (field === "funding_total") return `$${value.toLocaleString("en-US")}`;
  if (field === "headcount_range") return `${value.replace("-", "–")} people`;
  return String(value);
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
                "Dec"];

export function formatDate(date) {
  const [year, month, day] = date.split("-");
  return `${Number(day)} ${MONTHS[Number(month) - 1]} ${year}`;
}

// Keeps the timestamp's own offset, so every viewer reads the same wall-clock time.
export function formatTime(timestamp) {
  const parts = /^(\d{4})-(\d\d)-(\d\d)[T ](\d\d:\d\d)[^Z+-]*(Z|[+-]\d\d:\d\d)$/i.exec(timestamp);
  if (!parts) return timestamp;
  const [, year, month, day, time, offset] = parts;
  const zone = /^(z|[+-]00:00)$/i.test(offset) ? "UTC" : `UTC${offset}`;
  return `${Number(day)} ${MONTHS[Number(month) - 1]} ${year}, ${time} ${zone}`;
}

export const formatUnits = (units) => `${units} ${units === 1 ? "unit" : "units"}`;

export const plural = (count, noun) => `${count} ${noun}${count === 1 ? "" : "s"}`;

export function normaliseDomain(text) {
  return text.trim().toLowerCase().replace(/\.$/, "").replace(/^www\./, "");
}

// The service strips one leading "www." from any domain it is given, so a domain that
// itself starts with "www." is written with one more.
export function domainPath(domain, suffix = "") {
  const written = domain.startsWith("www.") ? `www.${domain}` : domain;
  return `/dossiers/${encodeURIComponent(written)}${suffix}`;
}
