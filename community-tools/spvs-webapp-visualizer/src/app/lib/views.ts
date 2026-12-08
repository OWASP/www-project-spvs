/**
 * The view registry: the single list the nav, the router and the lazy
 * loader all read from. Adding a view means adding one entry here.
 *
 * `group` drives the four nav groups from the brief. `phase` records
 * which build phase a view lands in, so the shell can show what is not
 * built yet instead of routing to a blank screen.
 */

export type ViewGroup = "explore" | "map" | "assess" | "learn";

export interface ViewDef {
  id: string;
  /** Number from the brief, shown in the nav for cross-referencing. */
  n: number;
  title: string;
  /** The question this view answers, shown as the page subtitle. */
  question: string;
  group: ViewGroup;
  phase: number;
}

export const GROUP_LABELS: Record<ViewGroup, string> = {
  explore: "Explore",
  map: "Map",
  assess: "Assess",
  learn: "Learn",
};

export const VIEWS: ViewDef[] = [
  { id: "web", n: 1, title: "Control web", question: "What is in the standard, and where does each level add work?", group: "explore", phase: 1 },
  { id: "sunburst", n: 2, title: "Zoomable sunburst", question: "What sits under this area?", group: "explore", phase: 5 },
  { id: "subway", n: 3, title: "Subway map", question: "Where in my pipeline does this apply?", group: "explore", phase: 5 },
  { id: "table", n: 4, title: "Periodic table", question: "Which controls match this filter?", group: "explore", phase: 1 },
  { id: "heatmap", n: 5, title: "Density heatmap", question: "Where is the standard dense or thin?", group: "explore", phase: 1 },
  { id: "constellation", n: 6, title: "Constellation", question: "Which controls share themes?", group: "explore", phase: 5 },

  { id: "sankey", n: 7, title: "Sankey", question: "Which stages address which external risks or practices?", group: "map", phase: 3 },
  { id: "risk", n: 8, title: "Risk lens", question: "What addresses this CI/CD risk, and how covered am I?", group: "map", phase: 3 },
  { id: "lookup", n: 9, title: "Framework lookup", question: "I have this external ID - what does it correspond to here?", group: "map", phase: 3 },

  { id: "radar", n: 10, title: "Gap radar", question: "Which stages are furthest from the target?", group: "assess", phase: 2 },
  { id: "equaliser", n: 11, title: "Level equaliser", question: "Am I building on gaps?", group: "assess", phase: 2 },
  { id: "matrix", n: 12, title: "Matrix", question: "Record status across the whole standard, fast.", group: "assess", phase: 2 },
  { id: "diff", n: 13, title: "Layer diff", question: "What changed between two assessments?", group: "assess", phase: 4 },
  { id: "teams", n: 14, title: "Team comparison", question: "How do teams compare by stage?", group: "assess", phase: 4 },
  { id: "target", n: 15, title: "Current vs target", question: "What is required but not met?", group: "assess", phase: 4 },
  { id: "roadmap", n: 16, title: "Roadmap", question: "In what order should we close the gaps?", group: "assess", phase: 4 },
  { id: "peers", n: 17, title: "Peer overlay", question: "How do we compare with peers?", group: "assess", phase: 4 },

  { id: "skilltree", n: 18, title: "Skill tree", question: "How far through each area are we?", group: "learn", phase: 5 },
  { id: "history", n: 19, title: "Version history", question: "What changed between SPVS versions?", group: "learn", phase: 5 },
  { id: "replay", n: 20, title: "Attack replay", question: "How does an attack unfold, and what would stop it?", group: "learn", phase: 5 },
];

export const VIEWS_BY_ID: ReadonlyMap<string, ViewDef> = new Map(VIEWS.map((v) => [v.id, v]));

export function viewsInGroup(group: ViewGroup): ViewDef[] {
  return VIEWS.filter((v) => v.group === group);
}
