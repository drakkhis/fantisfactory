# FantisFactory — Narrative & Voiceover Lore Glossary

## 1. Speaker Persona & Directing Notes

- **Speaker Name (`UFGMessageSender.mSenderName`):** **`Master Aldric`**
- **Voice Profile (`voice-studio`):** `fantis_wizard` (deep velvet-bass eccentric Archmage)
- **Engine & Audio FX:** `qwen-clone` (`1.7B`) with `--fx clean` (`48 kHz`, `16-bit PCM`, mono `.wav`)
- **Character Voice:** Theatrical, dry-humored, slightly pompous yet oddly fond of his mortal Apprentice. Treats industrial automation as sacred arcane craft and frames corporate bureaucracy as Guild decrees, candle allowances, and Tower construction deadlines.
- **Mixed Alien Conversations (`Alien/` & `MAM/AlienTech*`):** Keep all `Sender_Aliens` turns (`???`) **unchanged** (verbatim text and vanilla timing/audio preservation plan for later waves); replace **only** ADA's spoken turns with Master Aldric reacting to the eldritch whispers.

### Strict `qwen-clone` Script Writing Rules
1. **No Chatterbox tags:** Never insert `[chuckle]`, `[sigh]`, `[cough]`, or any `[bracketed]` direction tags — `qwen-clone` reads brackets aloud as words. Convey cadence and amusement purely through punctuation (`...`, `,`, `—`, `!`).
2. **Concise subtitle segments:** Keep each `mSubtitles[i]` line clean, natural to speak in one breath, and `<= ~28 words` so it fits Satisfactory's HUD popup box cleanly.
3. **Zero leaked sci-fi terms:** Never use `FICSIT`, `ADA`, `Pioneer`, `Space Elevator`, `Project Assembly`, `Drop Pod`, `Build Gun`, `Xeno-Zapper`, `Chainsaw`, `Biomass Burner`, `MASSAGE-2`, `MAM`, or `AWESOME` in Master Aldric lines, titles, or Codex bodies.

---

## 2. Canonical Fantasy Terminology Mapping (Tiers 0–9)

| Vanilla Satisfactory Term | FantisFactory Replacement | Notes |
| :--- | :--- | :--- |
| **ADA** | **Master Aldric** | Archmage guiding the Apprentice via arcane sending-conduit |
| **Pioneer** | **Apprentice** | Novice builder tasked with raising the Master's Tower |
| **FICSIT / FICSIT Inc.** | **The Arcane Guild / Master Aldric's Guild / the Order** | Use whichever fits the sentence naturally |
| **Project Assembly** | **The Great Work / raising the Spire of Ascension** | Building Master Aldric's Tower |
| **Space Elevator** | **The Spire of Ascension** | Master Aldric's Tower (Phases 1–5) |
| **The HUB / Drop Pod** | **The Keep / Arrival Vessel** | Frontier lodge & portal arrival craft |
| **Build Gun** | **Architect's Staff** | Drafting staff for building & salvaging |
| **Xeno-Zapper / Xeno-Basher** | **Warding Rod (Spark-Rod) / Thunder-Maul** | Early melee defense tools |
| **Resource Scanner** | **Divining Sense / Dowsing Compass** | Ore/node pulse sense |
| **Chainsaw** | **Woodcutter's Axe** | Fuel-free Tier 0 forestry axe |
| **Portable Miner / Miner Mk.1** | **Hand-Crank Pit Miner / Timber-Frame Auger** | Early manual & automated extractors |
| **Smelter / Foundry** | **Stone Bloomery / Reverberatory Foundry** | Ore smelting furnaces |
| **Constructor / Assembler** | **Guild Shaping Mill / Cobble & Gear Mason** | Single & dual-input workshops |
| **Biomass Burner / Coal Generator** | **Hearth Burner / Firetube Steam Boiler & Brass Steam Turbine** | Early & steampunk power |
| **Conveyor Belt / Lift (Mk.1–Mk.6)** | **Wooden Roller Belt / Wooden Bucket Lift** (through Astral Conduits) | Logistics tiers 0–9 |
| **Power Pole / Power Line** | **Timber Power Post / Copper Conduit Line** | Power distribution |
| **MAM (Molecular Analysis Machine)** | **Scholar's Study** | Field research & alchemy desk |
| **AWESOME Sink / Shop** | **Arcane Tribute Altar / Guild Vault** | Offering surplus crafts for Guild Scrip |
| **Iron Ore / Copper Ore / Limestone / Concrete** | **Bog Iron / Malachite / Rough Stone / Cut Stone** | Core Tier 0–1 mineral names |
| **Wood / Leaves / Biomass** | **Timber Logs / Wild Brush / Kindling** | Early fuel & building materials |
| **Copper Ingot / Wire / Cable** | **Smelted Copper Bar / Drawn Copper Wire / Insulated Conduit Braid** | Tier 0–1 metallurgy |
| **Iron Plate / Iron Rod / Screw** | **Wrought Iron Plate / Iron Nails & Fittings** | Tier 0–1 ironwork |
| **Rotors / Reinforced Iron Plate** | **Iron Gear / Reinforced Iron-Banded Timber** | Tier 2 mechanics |
| **Steel / Coal / Oil / Fuel / Aluminum / Uranium / SAM** | **High-Heat Steel / Surface Coal / Crude Aether / Distilled Aether Spirits / Mithril / Void-Shards / Astral Ore** | Tiers 3–9 |
| **MASSAGE-2(AB)b** | **Elderglen** (frontier valley/realm) | Setting name |
