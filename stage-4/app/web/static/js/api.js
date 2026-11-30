// The signed-in session and calls to the service's API.

const SESSION_KEY = "dossier.session";
const TIMEOUT_MS = 8000;

// Kept in the browser so that a reload, or an export and import of the service, keeps it.
export const session = {
  get() {
    try {
      return JSON.parse(localStorage.getItem(SESSION_KEY));
    } catch {
      return null;
    }
  },
  set: (value) => localStorage.setItem(SESSION_KEY, JSON.stringify(value)),
  clear: () => localStorage.removeItem(SESSION_KEY),
};

export function goToLogin() {
  const next = location.pathname + location.search;
  location.assign(`/login?next=${encodeURIComponent(next)}`);
}

// Resolves to one of:
//   {outcome: "ok", data}                 the service did it
//   {outcome: "refused", status, message} the service said no, in its error envelope
//   {outcome: "unknown"}                  no trustworthy answer; it may or may not have happened
export async function call(method, path, { body, key, anonymous = false } = {}) {
  const headers = { Accept: "application/json" };
  const token = anonymous ? null : session.get()?.token;
  if (token) headers.Authorization = `Bearer ${token}`;
  if (key) headers["Idempotency-Key"] = key;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  let data;
  try {
    response = await fetch(path, {
      method, headers, cache: "no-store", signal: AbortSignal.timeout(TIMEOUT_MS),
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    data = await response.json();
  } catch {
    return { outcome: "unknown" };
  }
  if (response.ok && data) return { outcome: "ok", data };
  const message = data?.error?.message;
  if (response.status >= 500 || !message) return { outcome: "unknown" };
  if (response.status === 401 && !anonymous) {
    session.clear();
    goToLogin();
  }
  return { outcome: "refused", status: response.status, message };
}

// Every dossier summary matching `q`, following the list's pages.
export async function listDossiers(q = "") {
  const dossiers = [];
  for (;;) {
    const query = new URLSearchParams({ q, limit: "200", offset: String(dossiers.length) });
    const result = await call("GET", `/dossiers?${query}`);
    if (result.outcome !== "ok") return result;
    dossiers.push(...result.data.dossiers);
    if (!result.data.has_more) return { outcome: "ok", data: dossiers };
  }
}
