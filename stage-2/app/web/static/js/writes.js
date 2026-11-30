// An idempotent write that can be retried safely when its outcome is unknown.

function newKey() {
  // getRandomValues, unlike randomUUID, also works when served over plain HTTP.
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

// While an outcome is unknown, sending the same request again reuses its key.
export function retryableWrite(send) {
  let pending = null;
  return async (path, body) => {
    const request = JSON.stringify([path, body ?? null]);
    if (pending?.request !== request) pending = { request, key: newKey() };
    const result = await send("POST", path, { body, key: pending.key });
    if (result.outcome !== "unknown") pending = null;
    return result;
  };
}

// Shows a write's refusal or uncertainty under `prefix`-error / `prefix`-uncertain;
// neither element exists otherwise.
export function writeFeedback(slot, prefix) {
  const show = (kind, title, detail) => {
    const node = document.createElement("div");
    node.className = `notice notice-${kind}`;
    node.setAttribute("data-testid", `${prefix}-${kind}`);
    node.setAttribute("role", kind === "error" ? "alert" : "status");
    const heading = document.createElement("strong");
    heading.textContent = title;
    const text = document.createElement("span");
    text.textContent = detail;
    node.append(heading, text);
    slot.replaceChildren(node);
  };
  return {
    clear: () => slot.replaceChildren(),
    refused: (message) => show("error", "Request refused", message),
    uncertain: (button) => show("uncertain", "We can't tell whether that worked",
      `The answer was lost on the way. Press ${button} again: it retries the same request and will not start it twice.`),
  };
}
