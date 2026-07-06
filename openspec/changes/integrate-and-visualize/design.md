# Design — integrate-and-visualize

## Context

We are integrating the Reflex-Perplexica search engine (FYOA) into the SvelteKit portfolio website (`stussysenik.com/works` located locally in `~/Desktop/sveltekit-portfolio-forever`).
For the graph view, we want to construct an interactive network visualization mapping conversation nodes (chats), interlinked keywords (topics), and external source domains (citations) using a lightweight React wrapper for Cytoscape.js or Vis.js within our design system.
For query time-awareness, we will dynamically inject the current UTC datetime into the LLM system prompt for search planning and synthesis, allowing the LLM to ground statements referencing "recent," "today," "this month," etc.

## Goals / Non-Goals

**Goals:**
- Unhide and promote the FYOA project card to the very top of `sveltekit-portfolio-forever/src/routes/works/+page.svelte`.
- Create a dedicated graph visualization component inside `packages/design-system` using Vis.js / Cytoscape.js.
- Expose a new route (`/graph`) in the Reflex app that renders the interactive network graph of the user's research history.
- Inject dynamic system datetime context into the DSPy/LLM search planning and synthesis pipelines.

**Non-Goals:**
- Full 3D force-directed graph representations (keep it simple, 2D, lightweight, and responsive).
- Modifying SvelteKit site styling or build config beyond adjusting the project showcase array.
- Storing full-text vector similarities for concepts (use simple hashtag/keyword mappings extracted during synthesis).

## Decisions

### D1 — SvelteKit Showcase Placement
The project `"FYOA: Find your own answer"` inside `/Users/s3nik/Desktop/sveltekit-portfolio-forever/src/routes/works/+page.svelte` is currently positioned in the middle of the array with `hidden: true`. We will move this object to index `0` of the `projects` array and remove `hidden: true`. We will also adjust its category to `"personal software"` to align with similar entries.

### D2 — Network Graph Visualization
We will introduce a client-side visualization library (e.g., `vis-network` or `cytoscape`) in `packages/design-system` packaged inside an `InteractiveGraph` React component.
- Nodes will represent:
  - Chats (distinct styling, clickable to navigate to the chat).
  - Key concepts/topics (derived from chat tags/topics).
  - Cited source domains (e.g., `wikipedia.org`).
- Edges will represent:
  - Chat -> Concept.
  - Chat -> Source Domain.
We will expose an API endpoint on the backend that fetches all non-trashed chats, extracts keyword tags, maps citations to domains, and outputs a JSON node-link structure.

### D3 — Dynamic Temporal Prompt Context
To solve time-awareness, the planning and synthesis prompts must not be static. In `reflex_perplexica/brain/` (or wherever DSPy signatures are declared), the system prompt template will receive the current date and day of week:
```python
current_time_context = f"Current UTC Date: {datetime.utcnow().strftime('%Y-%m-%d (%A)')}"
```
This context will be appended to the LLM system prompts so the model resolves relative time references correctly.

## Risks / Trade-offs
- Client-side rendering performance with hundreds of chats: we will cap the returned nodes to the 50 most recent chats to keep layout calculations under 100ms.
- SvelteKit embed sandboxing: since works page renders projects inside iframe, we must ensure CSP allows framing (it already has `launch: true` configured which redirects instead of embedding if framing is blocked).
