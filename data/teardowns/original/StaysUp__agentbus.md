> **Uncorrected model output.** Kept for comparison and may contain errors. The corrected version is [StaysUp__agentbus.md](../StaysUp__agentbus.md).

# StaysUp/agentbus

## What it does
AgentBus is a Go-based cross-vendor middleware and gateway for coding agents like Claude Code and Codex [[1]](<https://github.com/StaysUp/agentbus>)[[2]](<https://github.com/StaysUp/agentbus#readme>). It routes model calls, tracks costs, sandboxes file changes, and logs agent session conversations locally [[2]](<https://github.com/StaysUp/agentbus#readme>).

## Problem and buyer
Software developers using multiple AI coding tools face fragmented control, lack of cost visibility, and unmanaged file modifications across vendors [[2]](<https://github.com/StaysUp/agentbus#readme>).

## Paid offering and pricing
StaysUp mentions Lore Bug as a hosted AgentBus service for teams [[5]](<https://staysup.io>). Currently, lorebug.art is marked under construction with early access and provides no pricing, login, launch date, or named customers [[6]](<https://lorebug.art>)[[7]](<https://staysup.io/teams>).

## Alternatives
Not found.

## Adoption evidence
Independent adoption evidence is not found [[1]](<https://github.com/StaysUp/agentbus>). The project self-reported running 751 agent sessions against shared memory, but this reflects an internal measurement write-up rather than customer adoption [[1]](<https://github.com/StaysUp/agentbus>)[[5]](<https://staysup.io>).

## Risks and open questions
The project has no identified open-source license [[1]](<https://github.com/StaysUp/agentbus>). Its GitHub interest metrics exhibit anomalous behavior, including a single-day spike accounting for 67.9% of its recent 30-day star additions [[1]](<https://github.com/StaysUp/agentbus>).

## Case for
AgentBus unifies cross-vendor AI coding agents under one local gateway and control API [[2]](<https://github.com/StaysUp/agentbus#readme>). It tracks per-model costs, records full conversations, and supports sandboxed execution modes to inspect file changes before applying them [[2]](<https://github.com/StaysUp/agentbus#readme>). Furthermore, coordinator agents can programmatically leverage the AgentBus tool API to launch and manage sessions across other agents automatically [[2]](<https://github.com/StaysUp/agentbus#readme>).

## Case against
The repository lacks an explicit open-source license, presenting compliance risks [[1]](<https://github.com/StaysUp/agentbus>). There is no independent evidence of production adoption [[1]](<https://github.com/StaysUp/agentbus>). The planned commercial service lorebug.art is under construction without pricing, logins, or named customers [[6]](<https://lorebug.art>)[[7]](<https://staysup.io/teams>). Additionally, the project experienced an unexplained star spike where over two-thirds of its monthly stars arrived on one day [[1]](<https://github.com/StaysUp/agentbus>)[[3]](<https://hn.algolia.com/?type=story&q=agentbus>).

## Sources
1. <https://github.com/StaysUp/agentbus>
2. <https://github.com/StaysUp/agentbus#readme>
3. <https://hn.algolia.com/?type=story&q=agentbus>
4. <https://agentbus.art>
5. <https://staysup.io>
6. <https://lorebug.art>
7. <https://staysup.io/teams>
