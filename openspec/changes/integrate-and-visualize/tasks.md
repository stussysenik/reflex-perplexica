# Tasks — integrate-and-visualize

## 1. SvelteKit Portfolio Integration
- [x] 1.1 Edit `/Users/s3nik/Desktop/sveltekit-portfolio-forever/src/routes/works/+page.svelte`: Move the `"FYOA: Find your own answer"` project block to the top of the `projects` array, change `category` to `"personal software"`, and remove `hidden: true`.
- [x] 1.2 Validate: Run the SvelteKit portfolio locally (if dev command exists) or verify the array syntax compiles cleanly without typescript errors.

## 2. Temporal Context Anchoring (Time-Awareness)
- [x] 2.1 Update DSPy signatures/prompts in `reflex_perplexica/brain/`: Dynamically format and inject the current UTC date (e.g., `YYYY-MM-DD (DayOfWeek)`) into the system prompt parameters before invoking Cerebras or NVIDIA embedding lanes.
- [x] 2.2 Add unit/integration test to check that the current date context is present in planning requests.

## 3. Interactive Concept Graph
- [x] 3.1 Expose a REST endpoint or Reflex event handler that retrieves non-trashed chats from SurrealDB, tokenizes key terms or extracts domains, and returns a JSON payload containing nodes and edges.
- [x] 3.2 Add `vis-network` (or `cytoscape`) package to `packages/design-system/package.json`.
- [x] 3.3 Create a React wrapper component `InteractiveGraph.tsx` in `packages/design-system` that consumes the node-edge JSON and renders the network graph.
- [x] 3.4 Bind `InteractiveGraph` inside `reflex_perplexica/design_system.py`.
- [x] 3.5 Create a `/graph` page or tab in `reflex_perplexica` that renders the graph component and handles node click events (redirecting the user to `/c/{chat_id}`).
- [x] 3.6 Verify: Run E2E tests and ensure the graph renders and functions correctly inside Chrome.
