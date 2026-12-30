# F.I.T. flow

```mermaid
flowchart TD
  A[You give it something<br/>video, photo, voice, message, link] --> B[AI agent<br/>any agent that supports MCP]
  B --> C[Open a case<br/>safe copy, file type]
  C --> D[List the claims<br/>who, where, when, what]
  D --> E[Pick useful checks]
  E --> F
  subgraph F[Check tools, 29]
    F1[Look, 6<br/>face swap, face and neck, lip sync,<br/>AI image, edited areas, missing frames]
    F2[Listen, 8<br/>AI voice, audio cuts, public figure voice, transcript,<br/>sounds, electric hum, aircraft, same AI tool]
    F3[Place, 4<br/>signs, visual clues, landmarks, maps]
    F4[Time, 3<br/>sun and shadow, weather, public events]
    F5[Source, 4<br/>file info, content credentials, original, copies]
    F6[Links, 4<br/>website age, copycat address, related sites, scam reports]
  end
  F --> G[Evidence cards<br/>finding, proof, certainty, limits]
  G --> H{Weigh the evidence<br/>fixed rules}
  H -->|needs more| E
  H --> I1[Impossible] --> J[Report with sources]
  H --> I2[Doesn't add up] --> J
  H --> I3[No conflict found] --> J
  H --> I4[Not enough to tell] --> J
```

The agent lists claims and picks checks. The MCP server opens the case, runs the checks, weighs the evidence and writes the report.
The other 3 of the 32 tools are the "Think" ones: pull out claims, weigh evidence, write the report.

## Verdict rules (as built)
- **Impossible:** an exact check disagrees, and a person confirmed the measurements.
- **Doesn't add up:** one strong clue disagrees, or weak clues of two different kinds do.
- **No conflict found:** two different kinds of check agree with the claim, at least one of them strongly, and nothing disagrees. This is not "real".
- **Not enough to tell:** anything else.
