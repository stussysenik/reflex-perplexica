"""Reflex bindings for the `@reflex-perplexica/design-system` React package.

Each class is a thin `rx.Component` binding a wrapped Carbon+CVA primitive from the
local TS package (built to `dist/`). Reflex converts each snake_case prop to the
camelCase name the TS component expects (`label_text` -> `labelText`), so these
mirror the `*Props` interfaces in `packages/design-system/src/components/*`.

The `file:` version specifier is required: Reflex's package-name resolver otherwise
parses the first path segment of a bare `../a/b` spec as the version (collapsing it
to `..`); the `:` routes it through the branch that preserves the spec verbatim.
"""

from __future__ import annotations

import reflex as rx

_LIBRARY = "@reflex-perplexica/design-system@file:../packages/design-system"


class _Carbon(rx.Component):
    """Shared base: every primitive needs Carbon's prebuilt stylesheet once."""

    library = _LIBRARY
    is_default = False

    def add_imports(self) -> dict[str, str]:
        # Side-effect CSS import. The wrapper puts Carbon in the `components`
        # cascade layer — its unlayered HTML5 reset would otherwise beat every
        # layered Tailwind utility (e.g. `lg:hidden` on <nav>).
        return {"": "@reflex-perplexica/design-system/carbon.css"}


class Button(_Carbon):
    """Carbon button wrapped with CVA variants (design-system `Button`)."""

    tag = "Button"

    variant: rx.Var[str]  # primary | secondary | tertiary | ghost | danger
    size: rx.Var[str]  # sm | md | lg
    disabled: rx.Var[bool]

    on_click: rx.EventHandler[lambda _e: []]


class TextInput(_Carbon):
    """Carbon text input; `size` is the CVA axis (design-system `TextInput`)."""

    tag = "TextInput"

    id: rx.Var[str]
    label_text: rx.Var[str]
    placeholder: rx.Var[str]
    value: rx.Var[str]
    disabled: rx.Var[bool]
    hide_label: rx.Var[bool]
    size: rx.Var[str]  # sm | md | lg (default lg)

    on_change: rx.EventHandler[lambda e: [e.target.value]]
    on_submit: rx.EventHandler[lambda: []]  # Enter in the single-line input


class Tag(_Carbon):
    """Carbon tag mapped to a semantic intent vocabulary (design-system `Tag`)."""

    tag = "Tag"

    variant: rx.Var[str]  # neutral | info | success | warning | danger
    size: rx.Var[str]  # sm | md


class Tile(_Carbon):
    """Carbon tile; `density` is the CVA axis (design-system `Tile`)."""

    tag = "Tile"

    density: rx.Var[str]  # comfortable | compact


class Loading(_Carbon):
    """Carbon spinner (design-system `Loading`)."""

    tag = "Loading"

    size: rx.Var[str]  # sm | md
    active: rx.Var[bool]
    with_overlay: rx.Var[bool]
    description: rx.Var[str]


class CitedText(_Carbon):
    """Answer text with interactive `[n]` markers (design-system `CitedText`)."""

    tag = "CitedText"

    text: rx.Var[str]
    valid_indices: rx.Var[list[int]]
    size: rx.Var[str]  # sm | md
    streaming: rx.Var[bool]  # word-by-word reveal for the active turn (D3)

    on_cite: rx.EventHandler[lambda index: [index]]


class IconSwap(_Carbon):
    """Animated Send↔Stop / Copy↔Check icon swap (design-system `IconSwap`).

    Pass exactly two icons as children; `active` cross-fades to the second.
    """

    tag = "IconSwap"

    active: rx.Var[bool]


class ComposerInput(_Carbon):
    """Auto-growing multiline composer (design-system `ComposerInput`)."""

    tag = "ComposerInput"

    id: rx.Var[str]
    value: rx.Var[str]
    placeholder: rx.Var[str]
    aria_label: rx.Var[str]
    disabled: rx.Var[bool]
    busy: rx.Var[bool]
    min_rows: rx.Var[int]
    max_rows: rx.Var[int]

    on_change: rx.EventHandler[lambda e: [e.target.value]]
    on_submit: rx.EventHandler[lambda: []]


class StickToBottom(_Carbon):
    """Conversation scroll container with user-scroll unlock (design-system `StickToBottom`)."""

    tag = "StickToBottom"

    streaming: rx.Var[bool]


class SourceCard(_Carbon):
    """A numbered source in the sources panel (design-system `SourceCard`)."""

    tag = "SourceCard"

    index: rx.Var[int]
    title: rx.Var[str]
    url: rx.Var[str]
    snippet: rx.Var[str]
    state: rx.Var[str]  # default | highlighted


class ProgressTimeline(_Carbon):
    """Live research progress with stage attribution (design-system `ProgressTimeline`)."""

    tag = "ProgressTimeline"

    steps: rx.Var[list[dict]]  # {stage, label, elapsedMs}
    eta_label: rx.Var[str]
    phase_label: rx.Var[str]  # current phase, shown on the skeleton before the first substep
    state: rx.Var[str]  # running | done | error


class ActionBar(_Carbon):
    """Per-answer action bar (design-system `ActionBar`)."""

    tag = "ActionBar"

    bookmarked: rx.Var[bool]
    tts_state: rx.Var[str]  # idle | playing | paused
    layout: rx.Var[str]  # row | wrap

    on_copy: rx.EventHandler[lambda kind: [kind]]
    on_share: rx.EventHandler[lambda: []]
    on_bookmark: rx.EventHandler[lambda: []]
    on_export_markdown: rx.EventHandler[lambda: []]
    on_export_pdf: rx.EventHandler[lambda: []]
    on_tts: rx.EventHandler[lambda: []]


class SuggestionChips(_Carbon):
    """Follow-up suggestion chips (design-system `SuggestionChips`)."""

    tag = "SuggestionChips"

    questions: rx.Var[list[str]]
    size: rx.Var[str]  # sm | md

    on_select: rx.EventHandler[lambda query: [query]]


class WidgetCard(_Carbon):
    """Live query widget card (design-system `WidgetCard`)."""

    tag = "WidgetCard"

    kind: rx.Var[str]  # weather | stock | calculation
    title: rx.Var[str]
    data: rx.Var[dict]


class FileUploader(_Carbon):
    """Composer attachment control (design-system `FileUploader`)."""

    tag = "FileUploader"

    files: rx.Var[list[dict]]  # {name, status, error?}
    accept: rx.Var[str]
    disabled: rx.Var[bool]
    state: rx.Var[str]  # idle | busy
    chat_id: rx.Var[str]

    on_select: rx.EventHandler[lambda names: [names]]
    on_remove: rx.EventHandler[lambda name: [name]]


class ModeSelector(_Carbon):
    """Speed/Balanced/Quality selector (design-system `ModeSelector`)."""

    tag = "ModeSelector"

    modes: rx.Var[list[dict]]  # {id, label, eta?}
    selected: rx.Var[str]
    size: rx.Var[str]  # sm | md

    on_select: rx.EventHandler[lambda mode: [mode]]


class CommandPalette(_Carbon):
    """Global ⌘K command palette (design-system `CommandPalette`).

    Registers its own Cmd/Ctrl-K listener, so mounting it in the shell is the
    whole integration.
    """

    tag = "CommandPalette"

    open: rx.Var[bool]
    commands: rx.Var[list[dict]]  # {id, label, hint?, group?}
    placeholder: rx.Var[str]
    size: rx.Var[str]  # md | lg

    on_open: rx.EventHandler[lambda: []]
    on_close: rx.EventHandler[lambda: []]
    on_select: rx.EventHandler[lambda command_id: [command_id]]


class InteractiveGraph(_Carbon):
    """Interactive node-link concept graph of chats (design-system `InteractiveGraph`)."""

    tag = "InteractiveGraph"

    data: rx.Var[dict]  # {nodes: [{id, label, title?, group?, val?}], edges: [{from, to, label?}]}

    on_node_click: rx.EventHandler[lambda node_id: [node_id]]


button = Button.create
text_input = TextInput.create
tag = Tag.create
tile = Tile.create
loading = Loading.create
cited_text = CitedText.create
icon_swap = IconSwap.create
composer_input = ComposerInput.create
stick_to_bottom = StickToBottom.create
source_card = SourceCard.create
progress_timeline = ProgressTimeline.create
action_bar = ActionBar.create
suggestion_chips = SuggestionChips.create
widget_card = WidgetCard.create
file_uploader = FileUploader.create
mode_selector = ModeSelector.create
command_palette = CommandPalette.create
interactive_graph = InteractiveGraph.create
