// Chooses the screen for the URL and draws the navigation shared by all of them.

import { goToLogin, session } from "./api.js";
import { el, testid } from "./dom.js";
import { authScreen } from "./screens/auth.js";
import { contestedScreen } from "./screens/contested.js";
import { dossierScreen } from "./screens/dossier.js";
import { evidenceScreen } from "./screens/evidence.js";
import { listScreen } from "./screens/list.js";

function topbar(path) {
  const user = session.get();
  const link = (href, label) =>
    el("a", { href, "aria-current": path === href ? "page" : null }, label);
  const account = user
    ? [testid("current-user", "span", { class: "user" }, `Signed in as ${user.display_name}`),
       testid("logout-button", "button", { type: "button", class: "button quiet", onclick: () => {
         session.clear();
         location.assign("/login");
       } }, "Log out")]
    : [link("/login", "Log in"), link("/signup", "Sign up")];
  return [
    el("a", { href: "/", class: "brand" }, el("img", { src: "/static/icon.svg", alt: "" }), "Dossier"),
    el("nav", { "aria-label": "Main" }, link("/", "Dossiers"), link("/contested", "Contested")),
    el("div", { class: "account" }, ...account),
  ];
}

// The raw segment goes to the API, which normalises it; decoding errors read as not found.
function decoded(segment) {
  try {
    return decodeURIComponent(segment);
  } catch {
    return segment;
  }
}

function route(path, screen) {
  if (path === "/signup" || path === "/login") return authScreen(screen, path.slice(1));
  if (!session.get()) return goToLogin();
  if (path === "/") return listScreen(screen);
  if (path === "/contested") return contestedScreen(screen);
  const dossier = /^\/dossiers\/(.*?)(\/evidence)?$/.exec(path);
  if (dossier) {
    const render = dossier[2] ? evidenceScreen : dossierScreen;
    return render(screen, decoded(dossier[1]));
  }
  return null;
}

document.getElementById("topbar").replaceChildren(...topbar(location.pathname));
route(location.pathname, document.getElementById("screen"));
