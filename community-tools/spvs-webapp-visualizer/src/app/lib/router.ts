/**
 * Hash routing and URL state. Pure except for the two functions that
 * explicitly read or write `location`.
 *
 * The URL carries view, filters and the selected control -- for example
 * `#/web?level=2&cicd=CICD-SEC-6&c=V3.4.1` -- so a screen can be shared
 * or bookmarked. **Assessment data never goes in the URL**: it is the
 * user's own evidence and notes, and URLs end up in chat logs, referrer
 * headers and browser history.
 */

export interface RouteState {
  /** View id, e.g. "web". Always present; defaults to the home view. */
  view: string;
  /** Filter params, each a list. Empty lists are omitted from the URL. */
  params: Record<string, string[]>;
  /** Selected control id, from `c=`. */
  control: string | null;
}

export const DEFAULT_VIEW = "web";

/** Params that are lists of values rather than single scalars. */
const LIST_PARAMS = new Set([
  "stage", "sub", "level", "tag", "cicd", "ssdf", "nist", "srcver", "status",
]);
/** Params carrying a single value. */
const SCALAR_PARAMS = new Set(["q", "target", "layer", "enh"]);

function isKnownParam(key: string): boolean {
  return LIST_PARAMS.has(key) || SCALAR_PARAMS.has(key);
}

/** Parse a hash like `#/web?level=1,2&c=V1.1.1` into state. */
export function parseHash(hash: string): RouteState {
  const raw = hash.replace(/^#\/?/, "");
  const [path = "", query = ""] = raw.split("?");
  const view = path.trim() || DEFAULT_VIEW;

  const params: Record<string, string[]> = {};
  let control: string | null = null;

  for (const [key, value] of new URLSearchParams(query)) {
    if (key === "c") {
      control = value || null;
      continue;
    }
    // Ignore anything we do not recognise rather than carrying it
    // forward: an unknown key is either a stale link or someone probing.
    if (!isKnownParam(key)) continue;
    const values = LIST_PARAMS.has(key)
      ? value.split(",").map((v) => v.trim()).filter(Boolean)
      : [value];
    if (values.length > 0) params[key] = values;
  }

  return { view, params, control };
}

/** Render state back to a hash. Stable key order keeps URLs comparable. */
export function buildHash(state: RouteState): string {
  const query = new URLSearchParams();
  for (const key of Object.keys(state.params).sort()) {
    const values = state.params[key] ?? [];
    if (values.length > 0) query.set(key, values.join(","));
  }
  if (state.control) query.set("c", state.control);
  const qs = query.toString();
  return `#/${state.view}${qs ? `?${qs}` : ""}`;
}

/** Read the current URL. */
export function readRoute(): RouteState {
  return parseHash(window.location.hash);
}

/**
 * Write state to the URL.
 *
 * `replace` is the default because filtering is not navigation -- pushing
 * every keystroke would make the Back button useless. View changes and
 * opening a control push, so Back does what a user expects.
 */
export function writeRoute(state: RouteState, replace = true): void {
  const next = buildHash(state);
  if (next === window.location.hash) return;
  const url = `${window.location.pathname}${window.location.search}${next}`;
  if (replace) window.history.replaceState(null, "", url);
  else window.history.pushState(null, "", url);
}
