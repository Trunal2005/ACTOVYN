# Workspace component guidelines

- Put the user's task or relevant input before configuration. Preserve exact user confirmation for a consequential action.
- Use the existing native dialog wrapper for modal focus and Escape handling. Supply an explicit initial focus target for search or form dialogs.
- Use a labeled file control or real button to open the chooser. Drop and paste can provide equivalent paths. Scope ScreenCoach uploads to the user's explicit input and preserve pixel editing before OCR.
- Keep visual evidence selectable and adjacent to the resulting interpretation. Treat retrieved content, diffs, and artifact previews as text.
- Use one main action per form and place feedback beside it. Reserve status announcements for real asynchronous transitions or results.
- Use responsive stacking for content panels. Use horizontal scroll inside an individual data table only when its column structure requires it.
