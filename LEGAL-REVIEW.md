# Publication and licensing review

Status: **ORC dataset reviewed**. The OGL dataset and the system assets are
reviewed in their own repositories.

This document records a conservative publication boundary. It is not legal
advice. Policies and licenses can change, so their current text must be checked
again immediately before release.

## Package split

1. **Game system** (`encounterplus/pf2e`) — schemas, forms, views, styling and
   scripts. It contains no rules records, and its inherited fonts and
   textures are reviewed there.
2. **This module** (`pf2e-content`) — the merged ORC records from every
   reviewed source pack, the project-authored Operations Center pages and the
   Encounter XP Planner record. Records keep their explicit record-level
   license markers, and the module carries the complete ORC notice set.
3. **Per-book ORC sources** — `compendium/packs` remains split by publication
   for review, attribution and rebuilding. Only the merged module is
   distributed, because installing both would duplicate entity IDs.
4. **Rage of Elements (OGL 1.0a)** — maintained and distributed separately as
   its own module. It is not included in this repository or relicensed as ORC
   content. ORC records may link to its records by route.
5. **Personal source modules** — content generated from purchased books,
   including extracted prose or art. These remain private and must not be
   committed or distributed.

## Current legal constraints

### Paizo Community Use Policy

Paizo's Community Use Policy can cover freely available, non-commercial tools
and digital material that use Paizo intellectual property. A compliant project
must remain free and accessible without a paywall or unrelated access hurdles,
must carry Paizo's current required notice, must reproduce applicable author or
artist credits, and must provide visible up-to-date project contact
information. The policy also prohibits copying Paizo's trade dress.

The exact notice required by the policy as of the review date is:

> Pathfinder 2E Remaster Content for Encounter+ uses trademarks and/or
> copyrights owned by Paizo Inc., used under Paizo's Community Use Policy
> (paizo.com/licenses/communityuse). We are expressly prohibited from charging
> you to use or access this content. Pathfinder 2E Remaster Content for
> Encounter+ is not published, endorsed, or specifically approved by Paizo.
> For more information about Paizo Inc. and Paizo products, visit paizo.com.

The repository notice includes a monitored GitHub contact. Keep that contact
current, and do not claim Paizo or Encounter+ endorsement.

### ORC Remaster rules

The ORC License covers functional game expressions such as rules, statblocks,
traits, classes, spells, actions, equipment mechanics, and character-sheet
methods when they are Licensed Material. It excludes Reserved Material such as
trademarks, trade dress, visual art, settings, locations, plots, characters,
organizations, and other protected proper-name material unless separately
licensed.

Any public module containing ORC Licensed Material needs the ORC Required
Notice, good-faith attribution to upstream licensors/creators, a Reserved
Material statement, and a statement identifying any expressly designated
Licensed Material. Do not relicense OGL-only material as ORC content.

### OGL legacy material

OGL content and ORC content require separate compliance paths. The
Remaster-compatible *Rage of Elements* records are therefore not part of this
module: they are distributed separately with the complete OGL 1.0a text and
Section 15 notice. Other OGL sources remain excluded unless they receive the
same source-specific review.

### Reference sites and structured staging data

Archives of Nethys publishes Paizo material under its own Community Use/OGL
notices and extensive source credits. Its public availability does not mean
that the site's compiled database, presentation, or API can automatically be
republished under an arbitrary software license. A public builder should fetch
only material independently permitted by the applicable Paizo/ORC/OGL terms,
retain source attribution, and avoid redistributing an AoN cache.

The private staging data used during development contained source-site IDs and
text extracted from owned PDFs. The public builder removes those fields and
publishes only the resulting ORC game mechanics and functional rules text. It
does not redistribute a source-site database or cache.

The PF2E for Foundry VTT project licenses its HTML/CSS/JavaScript under Apache
2.0, but its Pathfinder compendium content and art rely on separate Paizo and
Foundry licensing arrangements. The public packs therefore contain no Foundry
IDs, UUIDs, macros, art, or Foundry attribution claims.

### Public ORC content status

The ORC source allowlist currently contains 22 books whose Remaster editions
are identified as ORC releases. `Rage of Elements` is excluded from those ORC
packs and distributed separately under OGL 1.0a. Deity narrative,
creature/ancestry lore, class introductions,
setting prose, and background story prompts are also excluded as Reserved
Material or conservative publication holds.

The generated tree is checked for private extraction fields, email/watermark
patterns, Foundry identifiers and macros, deity records, license-boundary
errors, malformed collections, and missing source-specific notices.

## Publication checklist

- [x] current Community Use notice included and visible
- [x] project contact method included
- [x] ORC notices generated per ORC module; OGL-only source excluded from ORC packs
- [x] *Rage of Elements* (OGL 1.0a) kept out of this module
- [x] ORC source author attribution included
- [x] public compendium scan rejects PDFs, watermarks, private fields, source-site IDs, and campaign data
- [x] no claim of endorsement by Paizo, Encounter+, Foundry, or Archives of Nethys
- [x] clean-room archive inspection passes before uploading a release
