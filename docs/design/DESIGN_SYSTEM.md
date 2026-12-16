# ACTOVYN design system

The workspace uses near-black navigation, a slightly lighter working canvas, and ink-blue panels. Cyan marks focus, the primary action, and selected evidence. Use the named success, warning, and danger tokens alongside a text label or icon. Use the stronger control border for inputs and button affordances. The subtle divider is for separating groups.

| Role | Token |
| --- | --- |
| Navigation and base | `--bg-pure` |
| Canvas and recessed fields | `--bg-primary`, `--bg-secondary` |
| Panel, elevated and hover surfaces | `--surface`, `--surface-elevated`, `--surface-hover` |
| Text and focus | `--text`, `--secondary`, `--muted`, `--focus` |
| Borders and layout | `--border`, `--control-border`, `--sidebar-width`, `--header-height`, `--workspace-width` |

Use `frontend/src/design-tokens.css` as the shared source. Reuse module CSS for domain-specific layouts such as OCR regions and dependency edges. Use the existing VYN illustration and renderer for their established roles. The workspace uses flat rows for navigation and task entry, panels for editable content, and dividers for related evidence.
