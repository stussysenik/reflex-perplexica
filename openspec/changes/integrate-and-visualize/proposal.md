# Integrate and Visualize

## Why

Now that the core streaming and access gating are fully verified, the product needs to be integrated into the primary portfolio site (`stussysenik.com/works`). Additionally, we want to expand the design system with a graphical network representation of user conversations and concepts to interlink related context, and ensure search orchestration behaves reliably when handling time-relative user queries (such as "today's news" or "recent events") by making the prompt context dynamically aware of the current date and timezone.

## What Changes

- **SvelteKit Works Showcase:** Promote and unhide the "FYOA: Find your own answer" project card in `/Users/s3nik/Desktop/sveltekit-portfolio-forever/src/routes/works/+page.svelte`, moving it to the top of the showcase list and setting its status to visible.
- **Interactive Concept Graph:** Build an interactive node-edge graph view page (`/graph` or embedded tab) in the Reflex frontend using a lightweight client library like Vis.js or cytoscape.js, backed by a new Reflex state endpoint that queries SurrealDB for chat keywords and source domains to return linked conversation nodes.
- **Time-Aware LLM Prompting:** Inject dynamic UTC timestamps and user locale context directly into the search/synthesis LLM prompts within the DSPy research engine layer, preventing stale responses for time-relative search queries.

## Capabilities

### New Capabilities
- `concept-visualization`: Client-side interactive concept graph using Vis.js/cytoscape.js representing chats, interlinked keywords, and citation nodes.
- `temporal-context-anchoring`: Dynamic system-time injection into LLM prompts for reliable time-relative query orchestration.

### Modified Capabilities
- `portfolio-showcase`: SvelteKit portfolio unhides and displays FYOA as the first prominent project item.

## Impact

- `reflex_perplexica/`: Updates to states and pages to mount the new graph route/component.
- `packages/design-system/`: New React component for the network graph wrapper.
- `/Users/s3nik/Desktop/sveltekit-portfolio-forever/`: Updates to works showcase array to position FYOA at the top.
