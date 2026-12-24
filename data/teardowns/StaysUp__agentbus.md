# StaysUp/agentbus

## What it does
AgentBus is a Go-based cross-vendor middleware and gateway for coding agents like Claude Code and Codex [[1]](<https://github.com/StaysUp/agentbus>)[[2]](<https://github.com/StaysUp/agentbus#readme>). It routes model calls, tracks costs, sandboxes file changes, and logs agent session conversations locally [[2]](<https://github.com/StaysUp/agentbus#readme>).

## Problem and buyer
A stated problem or buyer: not found. The README says AgentBus runs coding agents the user already has, from several vendors, and records every step [[2]](<https://github.com/StaysUp/agentbus#readme>).

## Paid offering and pricing
StaysUp mentions Lore Bug as a hosted AgentBus service for teams [[5]](<https://staysup.io>). Currently, lorebug.art is marked under construction with early access and provides no pricing, login, launch date, or named customers [[6]](<https://lorebug.art>)[[7]](<https://staysup.io/teams>).

## Alternatives
Not found.

## Adoption evidence
Independent adoption evidence is not found [[1]](<https://github.com/StaysUp/agentbus>). The project self-reported running 751 agent sessions against shared memory, but this reflects an internal measurement write-up rather than customer adoption [[5]](<https://staysup.io>).

## Risks and open questions
The licence is the [Functional Source License, Version 1.1, ALv2 Future License](https://github.com/StaysUp/agentbus/blob/main/LICENSE) [[8]](<https://github.com/StaysUp/agentbus/blob/main/LICENSE>). Its GitHub interest metrics exhibit anomalous behavior, including a single-day spike accounting for 67.9% of its recent 30-day star additions [[1]](<https://github.com/StaysUp/agentbus>).

## Case for
AgentBus unifies cross-vendor AI coding agents under one local gateway and control API [[2]](<https://github.com/StaysUp/agentbus#readme>). It tracks per-model costs, records full conversations, and supports sandboxed execution modes to inspect file changes before applying them [[2]](<https://github.com/StaysUp/agentbus#readme>). Furthermore, coordinator agents can programmatically leverage the AgentBus tool API to launch and manage sessions across other agents automatically [[2]](<https://github.com/StaysUp/agentbus#readme>).

## Case against
There is no independent evidence of production adoption [[1]](<https://github.com/StaysUp/agentbus>). The planned commercial service lorebug.art is under construction without pricing, logins, or named customers [[6]](<https://lorebug.art>)[[7]](<https://staysup.io/teams>). Additionally, the project experienced an unexplained star spike where over two-thirds of its monthly stars arrived on one day [[1]](<https://github.com/StaysUp/agentbus>)[[3]](<https://hn.algolia.com/?type=story&q=agentbus>).

## Corrected after review
24 Dec 2026. Model's original text: [original/StaysUp__agentbus.md](original/StaysUp__agentbus.md).
- Risks: the original said there was no open-source licence. The repository has a licence file, linked above.
- Case against: removed the no-licence point and the compliance risk drawn from it.
- Adoption evidence: the 751-session figure now cites only staysup.io.
- Problem and buyer: removed problems the sources do not state.

## Sources
1. <https://github.com/StaysUp/agentbus>
2. <https://github.com/StaysUp/agentbus#readme>
3. <https://hn.algolia.com/?type=story&q=agentbus>
4. <https://agentbus.art>
5. <https://staysup.io>
6. <https://lorebug.art>
7. <https://staysup.io/teams>
8. <https://github.com/StaysUp/agentbus/blob/main/LICENSE>
