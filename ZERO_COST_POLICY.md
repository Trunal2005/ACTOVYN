# ACTOVYN zero-cost policy

**Maximum authorized additional expenditure is ₹0. No exceptions.** This policy applies to every part of the project, including development, testing, deployment, and runtime. It takes precedence over every other implementation requirement, including quality, scope, and delivery goals. The user's existing hardware, electricity, and internet connectivity are assumed.

## Allowed tools and resources

Part 05 uses checked free Whisper and Silero assets on the existing CPU. Provisioning is explicit and ordinary runtime is offline. [Speech verification and licenses](docs/research/PART_05_RESEARCH.md)

Part 04 adds no packages or model weights. Optional public GitHub source and metadata requests are user-triggered and unauthenticated. Local analysis, cached content and AI features use existing loopback services and hardware.

Part 03 adds one BSD-3-Clause PDF parser and one Apache-2.0 embedding model. Extraction, search, memory, and inference use the existing Windows hardware and loopback services. See the [Part 03 research and dependency checks](docs/research/PART_03_RESEARCH.md) for source and resource details.

Use free, open-source or otherwise appropriately licensed libraries, models, assets, and tools whose intended use costs ₹0. Public package registries and appropriately licensed downloads are permitted during setup when they satisfy this policy.

Keep all AI, ML, LLM, speech, vision, and agentic processing local on existing hardware wherever the project requires that processing. Deployment must use existing hardware. After installation, ACTOVYN's normal runtime must work on localhost without internet access. Serve required fonts, scripts, images, and other assets locally. Keep required APIs, databases, and other runtime services local and free of mandatory API keys.

Part 02 permits only controlled local WebGL for the original VYN model and the product illustration. The permitted inference path is the dedicated cloud-disabled Ollama process on loopback, with pinned local weights and no remote fallback.

## Prohibited costs and dependencies

- Paid APIs, hosted inference, subscriptions, cloud services, paid hosting, and premium UI components, including React Bits Pro.
- Paid fonts, animation tools or assets, stock assets, and 3D assets.
- Temporary free trials, promotional credits, and services that require payment details, including free tiers with that requirement.
- Purchases, billing activation, entry of payment information, subscriptions, and additional hardware purchases.

## Checks before integration

1. Verify the price and terms for the intended use, including any runtime limits or usage-based fees. Record the source and date checked.
2. Verify that each dependency, asset, model, tool, and service permits the intended use and distribution. Record applicable license terms and preserve required notices.
3. Check the CPU, RAM, GPU or VRAM, disk, and connectivity requirements that apply. Confirm the proposed usage is feasible on the existing hardware and at ₹0 before integrating it.
4. Use a genuinely free alternative when a requirement cannot be met reliably at ₹0. If no suitable alternative exists, document the limitation and skip the feature.

## Zero-Cost Compliance Report

End every implementation part with a report under this heading. Include:

- All newly introduced dependencies, models, assets, tools, and services. For each, record its intended use, license or terms, verified price, evidence checked, and hardware requirements as applicable.
- Mandatory runtime services and costs, including any required connectivity. State the total additional expenditure and mandatory runtime cost in rupees.
- The free alternatives used and any features skipped. Explicitly state when a category has no additions.
