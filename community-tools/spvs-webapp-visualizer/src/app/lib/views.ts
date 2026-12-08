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
  /**
   * What this view is, why it exists rather than reusing another one,
   * and how to read it -- shown in the per-view "about" disclosure.
   */
  interpret: string;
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
  {
    id: "web",
    n: 1,
    title: "Control web",
    question: "What is in the standard, and where does each level add work?",
    interpret:
      "Every control as one dot, arranged in five stage wedges and three concentric level rings, L1 innermost. This is the entry view and the only one with no empty state at all, because the point is to make the shape of the whole standard visible before a single control has been assessed -- first impression is \"here is how SPVS is organised\", not a blank screen. Read position as structure (closer to centre = more foundational, not \"easier\") and colour as the one thing that changes meaning: level before a workbook is loaded, status after, with the dots never moving.",
    group: "explore",
    phase: 1,
  },
  {
    id: "sunburst",
    n: 2,
    title: "Zoomable sunburst",
    question: "What sits under this area?",
    interpret:
      "The same stage → sub-category → control hierarchy as a zoomable multi-ring wheel instead of the control web's flat view. It exists because seeing all 291 controls at once is good for scale but bad for drilling into one branch's internal structure -- this view trades \"see everything\" for \"zoom into one thing\", for a narrower question like what sits under one sub-category. Click a ring to zoom in, the centre hub to zoom back out; the hub's number is always the control count of whatever is currently focused, not the standard's total.",
    group: "explore",
    phase: 5,
  },
  {
    id: "subway",
    n: 3,
    title: "Subway map",
    question: "Where in my pipeline does this apply?",
    interpret:
      "The standard's 48 sub-categories as stops along five stage lines, borrowing subway-map convention because a pipeline already runs in stages the same way a transit line runs in order. It exists for a sequential reading of the standard that the control web's radial layout doesn't give. Stop size is control count, not quality; once a workbook loads, a ring appears around the dot for completion without changing the dot itself, so size and progress stay visually separate.",
    group: "explore",
    phase: 5,
  },
  {
    id: "table",
    n: 4,
    title: "Periodic table",
    question: "Which controls match this filter?",
    interpret:
      "All 291 controls as individual tiles grouped by stage then sub-category, the most literal, index-like view in the set. It exists for scanning when you already roughly know what you're looking for, rather than for taking in overall shape. Colour is level, then status, same convention as elsewhere, but because each tile is small, the glyph next to the colour is often the faster read -- that pairing is deliberate, built so the picture survives greyscale and colour-blind reading.",
    group: "explore",
    phase: 1,
  },
  {
    id: "heatmap",
    n: 5,
    title: "Density heatmap",
    question: "Where is the standard dense or thin?",
    interpret:
      "A 48 (sub-category) by 3 (level) grid, shaded darker where more controls land. It exists to answer a question about the standard itself, not your team: where does SPVS concentrate its requirements. Darker means more controls at that level, not more difficulty or more risk -- a dense cell is where the most work is required, which is not the same as where you are furthest behind, a distinction that only sharpens once a workbook adds a completion column.",
    group: "explore",
    phase: 1,
  },
  {
    id: "constellation",
    n: 6,
    title: "Constellation",
    question: "Which controls share themes?",
    interpret:
      "The 24 content tags as circles sized by how many controls carry them, joined by edges weighted by shared controls, placed deterministically rather than by a force simulation so the same tag is always in the same spot. It is the one view about cross-cutting themes rather than stages or levels -- controls in different stages can share a theme (e.g. secrets handling), and nothing else here surfaces that. Circle size and edge thickness are counts, not colour-coded status; select a tag to read its actual control list rather than inferring it from the drawing.",
    group: "explore",
    phase: 5,
  },

  {
    id: "sankey",
    n: 7,
    title: "Sankey",
    question: "Which stages address which external risks or practices?",
    interpret:
      "Each stage's controls flow, as a ribbon sized by control count, toward whichever NIST 800-53, SSDF, or CI/CD Top 10 identifier they map to. It exists because SPVS is meant to compose with frameworks a team may already report against, so the question here is \"what else does complying with this also substantiate\" -- not your own status, which is why this view never recolours for a loaded workbook. Ribbon width is a count, not a weight; a control mapped to two targets is drawn, and counted, in both, so totals on the right exceed 291, and anything unmapped collects in its own node rather than vanishing.",
    group: "map",
    phase: 3,
  },
  {
    id: "risk",
    n: 8,
    title: "Risk lens",
    question: "What addresses this CI/CD risk, and how covered am I?",
    interpret:
      "The inverse of the Sankey's direction: pick one CI/CD Top 10 risk and see which controls the standard maps to it, by stage. It exists for a risk-first read (\"what's our exposure to this\"), which is how a security reviewer often starts, rather than the control-first framing most other views use. A mapping is the standard's own claim, not evidence of mitigation -- read every entry as \"the standard says this addresses it\", never as \"this is handled\" -- and the status glyph only appears once an assessment is loaded.",
    group: "map",
    phase: 3,
  },
  {
    id: "lookup",
    n: 9,
    title: "Framework lookup",
    question: "I have this external ID - what does it correspond to here?",
    interpret:
      "A search tool rather than a chart: type an external identifier and get the SPVS controls it corresponds to, in either direction. It exists because an auditor handed a NIST 800-53 ID and asked \"does SPVS cover this\" needs a direct, literal answer, not a picture to interpret. There is no colour here by design; the one thing to get right is that 800-53 identifiers match exactly -- CM-10 is not CM-10(1) -- unless \"include enhancements\" is ticked, since collapsing that distinction would silently change an answer someone might cite externally.",
    group: "map",
    phase: 3,
  },

  {
    id: "radar",
    n: 10,
    title: "Gap radar",
    question: "Which stages are furthest from the target?",
    interpret:
      "Five axes, one per stage, with three overlaid polygons for the cumulative targets L1, L1-L2 and L1-L3. It is the one view built specifically to answer \"which stage is weakest\", because an uneven polygon is obvious in a way six numbers in a table aren't. Before a workbook loads, the polygons show coverage -- how much of each stage each target brings into scope, the standard's own shape; once one loads, the identical polygons switch to completion, and only then does \"weakest stage\" become a statement about your team rather than about the standard.",
    group: "assess",
    phase: 2,
  },
  {
    id: "equaliser",
    n: 11,
    title: "Level equaliser",
    question: "Am I building on gaps?",
    interpret:
      "Named after an audio equaliser on purpose: one bar per level, grouped into five per-stage columns. It exists to ask a question about order, not volume -- are you building L2 or L3 work on a complete L1 foundation, or on sand -- which none of the cumulative views (radar, target) can show, since they only total across levels rather than scoring each one on its own. Each bar counts only what that level introduces at that stage, never cumulative with the level below it; a stage flagged \"L1 gaps remain\" is a sequencing warning, not a volume one.",
    group: "assess",
    phase: 2,
  },
  {
    id: "matrix",
    n: 12,
    title: "Matrix",
    question: "Record status across the whole standard, fast.",
    interpret:
      "The standard's own spreadsheet: stage across the columns, sub-category down the rows, one cell per control -- the view closest in spirit to the raw CSV. It exists for an unguided manual scan (a whole row red, a whole column green) rather than any pre-built question. In-place editing isn't built yet, so this is read-only until the next workbook upload; colour is level, then status, and the glyph is usually the faster read at this cell size.",
    group: "assess",
    phase: 2,
  },
  {
    id: "diff",
    n: 13,
    title: "Layer diff",
    question: "What changed between two assessments?",
    interpret:
      "Shown as \"Scope diff\": a table of what a higher target level adds, and a lower one drops, compared against each other directly. It exists for a planning question asked before any assessment exists -- \"what do we commit to moving from L1 to L2\" -- which is why it is one of the few views that works with zero data, comparing the standard against itself rather than against a team. Green marks an addition, red a drop; neither is a status judgement, only a direction-of-change marker.",
    group: "assess",
    phase: 4,
  },
  {
    id: "teams",
    n: 14,
    title: "Team comparison",
    question: "How do teams compare by stage?",
    interpret:
      "A plain table, one row per loaded or sample assessment, one column per stage plus an overall figure. It exists for a multi-team rollup, once more than one group has assessed against the same standard and someone needs them side by side -- a shape none of the single-assessment views (radar, target, matrix) are built for. Rows are deliberately not ranked or coloured by score; completion is always shown beside assessed coverage, so a team a third of the way through assessing doesn't read as one that's failing.",
    group: "assess",
    phase: 4,
  },
  {
    id: "target",
    n: 15,
    title: "Current vs target",
    question: "What is required but not met?",
    interpret:
      "A per-stage bar plus a table, both scoped to whichever target level is picked, combining planning and tracking in one view. With no workbook, the bar shows how much of each stage that target puts in scope -- a planning question; once one loads, the same bar switches to how much is actually met, and the table narrows to only what's outstanding -- a tracking question. The table shrinking as you assess more is the intended signal, not a bug.",
    group: "assess",
    phase: 4,
  },
  {
    id: "roadmap",
    n: 16,
    title: "Roadmap",
    question: "In what order should we close the gaps?",
    interpret:
      "The same outstanding-controls list as Current vs target, re-ordered into a fixed number of phases instead of shown flat. It exists to answer \"in what order should we close this\", which needed its own view because the ordering (level, then stage, then ID) is this tool's own opinion, not SPVS guidance -- worth noticing before treating the phase numbers as official. With no workbook loaded it plans the entire target scope from zero, a legitimate answer for a team that hasn't assessed yet.",
    group: "assess",
    phase: 4,
  },
  {
    id: "peers",
    n: 17,
    title: "Peer overlay",
    question: "How do we compare with peers?",
    interpret:
      "The team-comparison table again, pre-populated with five synthetic peer rows and, past five, a median. It exists because no real external benchmark for SPVS exists yet, so this illustrates what \"are we ahead or behind a plausible spread\" would look like, using data that's clearly fictional rather than leaving the comparison unbuilt. Every sample row is labelled in the table and in every export so it can't be mistaken for a real benchmark, and the median stays hidden below five peers so two or three synthetic rows can't be read as statistically meaningful.",
    group: "assess",
    phase: 4,
  },

  {
    id: "skilltree",
    n: 18,
    title: "Skill tree",
    question: "How far through each area are we?",
    interpret:
      "Named and styled after a game's skill tree: each sub-category is a branch, each level a tier that fills in as its controls are met. It exists to make partial progress feel legible rather than binary, the way a game shows \"60% to the next tier\" instead of locked or unlocked -- aimed at a team tracking progress over time, not a one-off audit. Nothing is actually locked and no tier depends on another; the standard itself defines no ordering between controls, so this view deliberately does not invent dependency lines it would then have to defend.",
    group: "learn",
    phase: 5,
  },
  {
    id: "history",
    n: 19,
    title: "Version history",
    question: "What changed between SPVS versions?",
    interpret:
      "A stacked bar per SPVS version showing how many controls it contributed, plus a table of every control renumbered since an earlier version. It exists because a standard that evolves can make a control a team already handled look like it vanished, when it was only renumbered -- this view is built specifically to catch that false regression before anyone concludes a control was dropped. \"New in 2.0\" is never guessed from a gap in the numbering; a control counts as new only when its own source_version field says 2.0.",
    group: "learn",
    phase: 5,
  },
  {
    id: "replay",
    n: 20,
    title: "Attack replay",
    question: "How does an attack unfold, and what would stop it?",
    interpret:
      "Three illustrative attack scenarios walked step by step across the pipeline stages, each step naming the specific controls that bear on it. It exists because a list of 291 controls doesn't on its own make the case for why any one of them matters -- this view connects a control back to a concrete consequence, which is a different kind of understanding than a completion score. These scenarios are this tool's own illustrations, not SPVS content, and say so on screen; each citation is tagged by effect -- prevent, detect, or limit impact, not interchangeable -- and once a workbook loads, each one also shows whether you actually meet it, turning the illustration into a question about your own exposure.",
    group: "learn",
    phase: 5,
  },
];

export const VIEWS_BY_ID: ReadonlyMap<string, ViewDef> = new Map(VIEWS.map((v) => [v.id, v]));

export function viewsInGroup(group: ViewGroup): ViewDef[] {
  return VIEWS.filter((v) => v.group === group);
}
