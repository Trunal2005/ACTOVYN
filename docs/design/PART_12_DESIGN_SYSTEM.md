# Part 12 design system

Inter remains the interface face, with the established Indic fallbacks. Page title sizing moves from 1.85–2.25 rem to 2–3 rem and uses weight 560 with a 1.12 line height. Main reading text moves from .9375 rem to 1 rem, section headings to 1.375 rem and panel headings to 1.125 rem. Metadata stays .8125 rem. Page summaries use a 66ch maximum measure.

The new workspace palette separates the navigation plane, reading canvas and controls. Cyan highlights interactive selection and ready signals retain explicit text. The engine uses a single summary surface with restrained accent color, rows for provider and capability details, and an underlined view selector. A focused control can scroll into view within the sidebar while Overview remains visible. Workflow detail disclosures retain native keyboard behavior, labels and text-based states.

The shell adjusts by its content container rather than requiring a desktop viewport. The existing reduced-motion preference remains authoritative. VYN's guide positioning now uses a collision-free candidate when available and falls back to its dock if nearby placements cover controls.

[Visual audit](PART_12_VISUAL_AUDIT.md) · Typography measurements (local run evidence)
