# CribShift selection research

Research snapshot: 2026-08-27.

## Local and prior-work inventory

The immediate `D:\我的\GitHub` workspace contained 244 non-hidden project
directories and 236 direct `README.md` files after excluding cache and task
folders. Their names and README first-screen descriptions were reviewed. The
inventory includes released or in-progress tools for furniture routing,
screen-print capacity, yarn and paint allocation, stage traffic, cable plans,
physical rearrangement, media delivery, accessibility, data migration, and
many developer preflights.

Prior memory was also checked for BalloonOrder, SofaPilot, MeshReady,
TeachGraph, ReapCheck, Syncuisine, Query Quilt, Data XRay Local, README
Flightcheck, ManualCare, and other researched or rejected directions. A local
README search found no CNC tool-magazine loading or tool-switch sequencing
project.

This is evidence of a scoped inventory, not a claim that all public software
has been exhaustively classified.

## Candidate comparison

| Candidate | User and real input | Core value | Decision |
| --- | --- | --- | --- |
| **CribShift: CNC magazine sequence compiler** | Small CNC shops; job/tool JSON plus current and fixed tools | Exact minimum-load job order, per-step unload/load sheet, and structural infeasibility evidence | **Selected.** Clear 60-second demo, no local product overlap, no runtime integration, bounded exact algorithm fits v0.1.0. |
| Wardrobe quick-change planner | Theatre wardrobe crew; scene gaps, layered garments, dressers, stations | Feasibility schedule and critical path for costume changes | Rejected. Useful, but too close to the local CueProof/stage-planning family and a crowded theatre cue ecosystem. |
| Bouquet batch allocator | Florists; stem lots, bouquet recipes, orders, substitutions | Allocate perishable stem lots and explain shortages | Rejected. Public repos are mostly CRUD storefronts, but the product shape repeats local exact inventory-allocation planners such as MeshReady and SkeinPlan. |
| Audio stem delivery preflight | Mix engineers; WAV/BWF stems and delivery rules | Alignment, loudness, channel, and sum checks | Rejected after finding direct competitors `wavcheck` and FinalPass, including FinalPass's folder-first stem QC and HTML reports. |
| Handbell assignment optimizer | Handbell choirs; MIDI/MusicXML and player limits | Assign bells and minimize handoffs | Rejected after finding Vibebells, which already accepts MIDI/MusicXML, models player experience, assigns multiple bells, and tracks swaps. |

## Five closest projects read in full

The following README pages were opened and read rather than judged from search
snippets alone.

1. [CNC ToolHub](https://github.com/bhowiebkr/CNC-ToolHub) manages tool
   libraries, projects, feeds/speeds, material data, and setup sheets.
   CribShift does not manage cutting parameters or a long-lived inventory. It
   consumes one reviewed batch and optimizes job order plus magazine
   transitions.
2. [CNC Tool Library Manager](https://github.com/TimPaterson/CNC-Tool-Library-Manager)
   translates and synchronizes CSV/TSV tool libraries between applications and
   machines. CribShift does not translate vendor formats or overwrite tool
   libraries; it produces a read-only operator plan from a small JSON contract.
3. [KTNS](https://github.com/ALBA-CODES/KTNS) is an algorithm experiment runner
   for published tooling-problem variants and benchmark instances. CribShift is
   an operator-facing packaged CLI with validation, fixed-tool constraints,
   precedence-aware planning, repair guidance, CSV/JSON/HTML artifacts, and a
   stable input contract.
4. [A Computational Study of the Tool Replacement Problem](https://github.com/INFORMSJoC/2023.0474)
   reproduces research comparisons over generated job sequences. CribShift is
   not a paper-reproduction harness: it solves a user's concrete batch and
   explains every physical magazine transition.
5. [orproblems](https://github.com/fontanf/orproblems) provides datasets,
   parsers, and solution checkers for many operations-research problems,
   including job sequencing and tool switching. CribShift is a narrow product,
   not a benchmark collection or solver framework.

## Selected product gap

The closest repositories split into two groups: shop-facing tool inventory and
parameter managers, or research-facing algorithm implementations and benchmark
collections. CribShift occupies the gap between them:

> A zero-runtime-dependency CLI that compiles one reviewed CNC batch into an
> exact, precedence-valid, minimum-load magazine plan an operator can inspect.

The differentiator is the complete workflow and contract, not a claim that the
underlying optimization problem is new. No claim is made that GitHub has no
other related project or that adoption is guaranteed.
