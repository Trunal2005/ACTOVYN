# Advisory planner architecture

The planner applies the existing local policy first, optionally asks the pinned base Qwen for one typed workflow label, and constructs context requirements and step previews from the server registry. Clear work recognized by the existing policy retains its registered workflow when the model abstains or disagrees. The Model Lab identifies the raw suggestion separately. Candidate-only suggestions remain confined to registered read workflows when the policy leaves the request unresolved. Model-generated paths, arguments, approvals and tool invocations are outside the response contract.

The advisory endpoint checks the shape of explicit context once supplied. Its response marks database scope as unverified because only the Action Agent engine validates current resource identity and executes. The preview creates no run or record. Already selected workflows and Teach Once retain existing direct execution, exact fresh approval and persisted read-back. Existing composed project and meeting workflows resolve evidence and verify state through their bounded steps.

The product exposes screen observation and guidance. Controlled browser actions on disposable fixtures were deferred, and native application automation remains outside this implementation.
