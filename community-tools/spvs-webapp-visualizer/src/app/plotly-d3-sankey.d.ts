/**
 * @plotly/d3-sankey has no types package of its own. It is a maintained
 * fork of d3-sankey@0.12.3 with an identical API (see package.json's
 * "comments.d3-sankey-fork"), so @types/d3-sankey's declarations apply
 * unchanged -- this just points them at the fork's module name.
 */
declare module "@plotly/d3-sankey" {
  export * from "d3-sankey";
}
