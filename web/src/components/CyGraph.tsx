import { useEffect, useRef } from "react";
import cytoscape from "cytoscape";
import type { Core, ElementDefinition, LayoutOptions, Stylesheet } from "cytoscape";

interface Props {
  elements: ElementDefinition[];
  style: Stylesheet[];
  layout: LayoutOptions;
  highlight?: string | null;
  onTap?: (data: Record<string, unknown>) => void;
  pathIds?: string[];
  className?: string;
  maxZoom?: number;
}

/** Thin React wrapper around a Cytoscape instance. */
export default function CyGraph({ elements, style, layout, highlight, onTap, pathIds, className, maxZoom = 2.5 }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const cyRef = useRef<Core | null>(null);
  const tapRef = useRef(onTap);
  tapRef.current = onTap;

  useEffect(() => {
    if (!ref.current) return;
    const cy = cytoscape({
      container: ref.current,
      elements,
      style,
      minZoom: 0.3,
      maxZoom,
      wheelSensitivity: 0.2,
    });
    cy.on("tap", "node, edge", (evt) => tapRef.current?.(evt.target.data()));
    cy.on("mouseover", "node", (evt) => {
      const n = evt.target;
      cy.elements().addClass("faded");
      n.closedNeighborhood().removeClass("faded");
    });
    cy.on("mouseout", "node", () => cy.elements().removeClass("faded"));
    // Run the layout by hand so an animated layout can be stopped on unmount.
    const run = cy.layout(layout);
    run.run();
    const resizeObserver = new ResizeObserver(() => {
      cy.resize();
      cy.fit(cy.elements(), 30);
    });
    resizeObserver.observe(ref.current);
    cyRef.current = cy;
    return () => {
      resizeObserver.disconnect();
      run.stop();
      cy.destroy();
      cyRef.current = null;
    };
    // Rebuild only when the data changes; style and layout are static per graph.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [elements]);

  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.elements().removeClass("hot");
    if (highlight) {
      const node = cy.getElementById(highlight);
      node.addClass("hot");
      node.connectedEdges().addClass("hot");
    }
  }, [highlight]);

  const pathKey = (pathIds ?? []).join("|");
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.elements().removeClass("path");
    for (const id of pathKey ? pathKey.split("|") : []) {
      const edge = cy.getElementById(id);
      edge.addClass("path");
      edge.connectedNodes().addClass("path");
    }
  }, [pathKey, elements]);

  return <div ref={ref} className={className} style={{ position: "absolute", inset: 0 }} />;
}
