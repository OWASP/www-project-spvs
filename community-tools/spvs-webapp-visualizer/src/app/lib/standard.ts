/**
 * Loads the bundled requirements CSV into the parsed model, once.
 *
 * The CSV is imported as a string at build time (`?raw`) rather than
 * fetched at runtime. That is what lets the built page work from
 * `file://` by double-click -- a fetch() there is blocked by the opaque
 * origin, which is exactly the trap the control explorer had to design
 * around.
 */

import csvText from "../../data/OWASP_SPVS_2.0_-en_Requirements.csv?raw";
import { parseStandard } from "../data/parse";
import type { Standard } from "../data/types";

/** The bundled SPVS 2.0 standard. Parsed once, at module load. */
export const standard: Standard = parseStandard(csvText, "2.0");

/**
 * Replace the loaded standard with a user-supplied CSV.
 *
 * Kept separate from `standard` so the bundled copy is always the
 * fallback: a bad upload throws and leaves the app on known-good data.
 */
export function parseUploaded(text: string, version = "custom"): Standard {
  return parseStandard(text, version);
}
