// Signup and login.

import { call, session } from "../api.js";
import { el, testid } from "../dom.js";

const FORMS = {
  signup: {
    title: "Create your account", submit: "Sign up", other: ["/login", "I already have an account"],
    inputs: [["display_name", "Display name", "text", "name", "signup-display-name"],
             ["email", "Email", "email", "email", "signup-email"],
             ["password", "Password (8 characters or more)", "password", "new-password",
              "signup-password"]],
  },
  login: {
    title: "Welcome back", submit: "Log in", other: ["/signup", "Create an account"],
    inputs: [["email", "Email", "email", "email", "login-email"],
             ["password", "Password", "password", "current-password", "login-password"]],
  },
};

// Only a path on this site, so a crafted link cannot send a new session elsewhere.
function destination() {
  const next = new URLSearchParams(location.search).get("next") ?? "/";
  const url = new URL(next, location.origin);
  return url.origin === location.origin ? url.pathname + url.search : "/";
}

export function authScreen(screen, mode) {
  const form = FORMS[mode];
  const fields = form.inputs.map(([name, label, type, autocomplete, id]) => {
    const input = testid(id, "input", { id, name, type, autocomplete });
    return { name, input, row: el("div", { class: "control" }, el("label", { for: id }, label), input) };
  });
  const errorSlot = el("div", { "aria-live": "polite" });
  const submit = testid(`${mode}-submit`, "button", { type: "submit", class: "button primary" },
    form.submit);

  async function send(event) {
    event.preventDefault();
    submit.disabled = true;
    errorSlot.replaceChildren();
    const body = Object.fromEntries(fields.map(({ name, input }) => [name, input.value]));
    const result = await call("POST", `/auth/${mode}`, { body, anonymous: true });
    if (result.outcome === "ok") {
      const { token, user_id, display_name } = result.data;
      session.set({ token, user_id, display_name });
      location.assign(destination());
      return;
    }
    submit.disabled = false;
    const message = result.outcome === "refused" ? result.message
      : "The service could not be reached. Please try again.";
    errorSlot.replaceChildren(testid("auth-error", "div",
      { class: "notice notice-error", role: "alert" }, message));
  }

  screen.replaceChildren(el("div", { class: "bento" },
    el("section", { class: "card hero half" },
      el("p", { class: "eyebrow" }, "Evidence-first company research"),
      el("h1", {}, "Every value, with the sentence that says so."),
      el("p", { class: "muted" }, "See what the web agrees on, where it disagrees, and what it does not say.")),
    el("section", { class: "card half" },
      el("h2", {}, form.title),
      el("form", { class: "stack", novalidate: true, onsubmit: send },
        ...fields.map((field) => field.row), errorSlot, submit),
      el("p", {}, el("a", { href: form.other[0] }, form.other[1])))));
}
