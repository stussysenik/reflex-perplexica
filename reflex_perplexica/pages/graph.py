"""Interactive concept graph page rendering the chat connection network."""

from __future__ import annotations

from typing import Any

import reflex as rx

from reflex_perplexica import design_system as ds
from reflex_perplexica.components.shell import app_shell
from reflex_perplexica.db.repos import chats as chats_repo


class GraphState(rx.State):
    """State management for retrieving and interacting with the chat concept graph."""

    graph_data: dict[str, list[dict[str, Any]]] = {"nodes": [], "edges": []}  # noqa: RUF012

    @rx.event
    async def on_load(self) -> None:
        try:
            self.graph_data = await chats_repo.get_chat_graph_data()
        except Exception as e:
            self.graph_data = {"nodes": [], "edges": []}
            return rx.toast(f"Failed to load graph: {e}")

    @rx.event
    def click_node(self, node_id: str) -> Any:
        if not (node_id.startswith("kw:") or node_id.startswith("domain:")):
            return rx.redirect(f"/c/{node_id}")
        label = node_id.split(":", 1)[1] if ":" in node_id else node_id
        return rx.toast(f"Topic/Source: {label}")


def graph() -> rx.Component:
    """The Graph page displaying the node-link interactive research map."""
    return app_shell(
        rx.box(
            rx.heading("Research Graph", size="7", class_name="font-semibold tracking-tight mb-2"),
            rx.text(
                "An interactive visualization of your active conversations, extracted keywords, and cited source domains. "
                "Drag nodes to rearrange, hover for details, and click chat nodes to jump directly into the conversation.",
                class_name="text-sm mb-6",
                color="var(--text-secondary)",
            ),
            rx.box(
                ds.interactive_graph(
                    data=GraphState.graph_data,
                    on_node_click=GraphState.click_node,
                    class_name="w-full h-[600px] rounded-xl border border-[var(--border-default)] shadow-sm",
                ),
                class_name="w-full flex-1 min-h-[500px]",
            ),
            class_name="w-full max-w-5xl mx-auto px-4 md:px-8 py-8 flex flex-col h-full min-h-0",
        )
    )
