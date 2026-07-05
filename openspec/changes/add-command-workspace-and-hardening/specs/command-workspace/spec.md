# command-workspace (delta)

## ADDED Requirements

### Requirement: Global command palette

The application SHALL provide a global command palette that opens with Cmd+K (macOS) or Ctrl+K, closes with Escape or backdrop dismissal, traps focus while open, and restores focus to the previously focused element on close.

#### Scenario: Open and close with the keyboard

- **GIVEN** any page of the application
- **WHEN** the user presses Cmd+K or Ctrl+K
- **THEN** the palette opens with its filter input focused
- **WHEN** the user presses Escape
- **THEN** the palette closes and focus returns to the previously focused element

### Requirement: Command set

The palette SHALL offer at minimum: start a new chat, navigate to Home, Library, Discover, and Settings, jump to a recent chat by title, switch the default research mode, and toggle the color theme — and filter commands as the user types.

#### Scenario: Filter and execute a navigation command

- **GIVEN** the palette is open
- **WHEN** the user types "lib"
- **THEN** the list narrows to matching commands including "Go to Library"
- **WHEN** the user presses Enter on it
- **THEN** the app navigates to the Library and the palette closes

#### Scenario: Jump to a recent chat

- **GIVEN** the user has at least one prior chat
- **WHEN** the user opens the palette and selects that chat's entry
- **THEN** the app navigates to that chat's `/c/{chat_id}` permalink

### Requirement: Keyboard-first accessibility

The palette SHALL be fully operable with the keyboard alone and expose correct semantics: the container as a modal dialog, the input as a combobox, results as a listbox with active-descendant highlighting via Arrow keys and execution via Enter.

#### Scenario: Keyboard-only operation with correct semantics

- **GIVEN** the palette is open
- **WHEN** the user navigates with ArrowDown/ArrowUp and presses Enter
- **THEN** the highlighted command executes
- **AND** assistive technology announces the dialog, combobox, and option roles
