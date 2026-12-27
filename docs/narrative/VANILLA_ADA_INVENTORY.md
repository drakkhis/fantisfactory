# Vanilla ADA & Narrative Inventory (Extracted from Game Data)

- **Generated (UTC):** `2026-11-28T13:29:59.3561576Z`
- **English Localization Entries Loaded:** `65037`
- **Total `UFGMessage` Assets:** `705` (`633` active, `72` legacy skipped)
- **Unique `UAkAudioEvent`s Loaded:** `636` (`0` extraction errors)
- **Active Speaker Breakdown:** `ada_only=578`, `mixed_ada_alien=50`, `alien_only=5`
- **Active Spoken Counts:** `1374` ADA segments (`17760` words), `136` Alien segments

---

## 1. Message Sender Assets (`UFGMessageSender`)

| Asset | Sender Name | Import Tag | Jingle | Presentation Music | Logo Material |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `Sender_ADA` | `ADA` | `ADA` | `Play_ADA_IncomingMessage_Jingle` | `Play_ADA_Presentation_Music_Test` | `MI_UI_ADALogo_Standard` |
| `Sender_ADA_Ficsmas` | `ADA` | `ADA_Ficsmas` | `Play_ADAFicsmas_IncomingMessage_Jingle` | `mus_ADA_Presentation_XmasTrash_Start` | `MI_UI_ADALogo_Ficsmas` |
| `Sender_ADA_Pelevator` | `ADA` | `ADA_Pelevator` | `Play_ADAFicsmas_IncomingMessage_Jingle` | `mus_ADA_Presentation_XmasTrash_Start` | `MI_UI_ADALogo_Pelevator` |
| `Sender_Aliens` | `???` | `Aliens` | `Play_ADA_IncomingMessage_Jingle` | `Play_ADA_Presentation_Music_Test` | `MI_UI_ADALogo_Standard` |
| `Sender_CEO` | `Caterina Parks` | `CEO` | `—` | `—` | `—` |

---

## 2. Active Categories Summary (Non-Legacy)

| Category | Msgs | `ada_only` | `mixed_ada_alien` | `alien_only` | ADA Segs | ADA Words | Sum Vanilla Dur |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Alien` | 27 | 0 | 27 | 0 | 93 | 1018 | 781.7s (13.0m) |
| `Ficsmas` | 61 | 61 | 0 | 0 | 115 | 1787 | 646.7s (10.8m) |
| `IntroSequence` | 1 | 1 | 0 | 0 | 41 | 194 | — |
| `MAM` | 155 | 132 | 23 | 0 | 367 | 5358 | 2401.8s (40.0m) |
| `Onboarding` | 12 | 12 | 0 | 0 | 41 | 628 | 256.9s (4.3m) |
| `OutroSequence` | 1 | 1 | 0 | 0 | 29 | 68 | — |
| `PElevator` | 39 | 39 | 0 | 0 | 46 | 558 | 219.6s (3.7m) |
| `PlayerActions` | 228 | 223 | 0 | 5 | 224 | 1979 | 737.2s (12.3m) |
| `Priority_Interruptions` | 3 | 3 | 0 | 0 | 3 | 18 | 9.5s (0.2m) |
| `ProjectAssembly` | 12 | 12 | 0 | 0 | 87 | 1220 | 465.2s (7.8m) |
| `Shop` | 40 | 40 | 0 | 0 | 101 | 1519 | 580.2s (9.7m) |
| `Tier1` | 3 | 3 | 0 | 0 | 15 | 223 | 92.3s (1.5m) |
| `Tier2` | 5 | 5 | 0 | 0 | 27 | 358 | 155.7s (2.6m) |
| `Tier3` | 9 | 9 | 0 | 0 | 36 | 495 | 193.7s (3.2m) |
| `Tier4` | 7 | 7 | 0 | 0 | 34 | 489 | 199.8s (3.3m) |
| `Tier5` | 6 | 6 | 0 | 0 | 22 | 360 | 143.7s (2.4m) |
| `Tier6` | 6 | 6 | 0 | 0 | 19 | 302 | 121.6s (2.0m) |
| `Tier7` | 6 | 6 | 0 | 0 | 22 | 354 | 136.7s (2.3m) |
| `Tier8` | 4 | 4 | 0 | 0 | 18 | 298 | 123.8s (2.1m) |
| `Tier9` | 6 | 6 | 0 | 0 | 30 | 479 | 194.6s (3.2m) |
| `Weather` | 2 | 2 | 0 | 0 | 4 | 55 | 23.0s (0.4m) |
| **TOTAL ACTIVE** | **633** | **578** | **50** | **5** | **1374** | **17760** | **7483.9s (124.7m)** |

> Note: `72` deprecated assets under `LegacyMessages/` are excluded above (`mIsLegacyMessage=true` or legacy path).

---

## 3. Mixed & Alien Conversations Audit (`Alien/`, `MAM/`, `PlayerActions/`)

### 3A. `Alien/` (27 Messages — Mercer Sphere / Somersloop Exchanges)

| Asset | Audio Event | Dur | Turns (`A`=ADA, `X`=Alien) | ADA Turns | Alien Turns |
| :--- | :--- | ---: | :--- | ---: | ---: |
| `MSG_Alien_Communication_S1_M1` | `Play_VO_Alien_Communication_S1_M1` | 16.12s | `XXAA` | 2 | 2 |
| `MSG_Alien_Communication_S1_M2` | `Play_VO_Alien_Communication_S1_M2` | 21.61s | `XXAA` | 2 | 2 |
| `MSG_Alien_Communication_S1_M3` | `Play_VO_Alien_Communication_S1_M3` | 27.14s | `XXXAAA` | 3 | 3 |
| `MSG_Alien_Communication_S1_M4` | `Play_VO_Alien_Communication_S1_M4` | 28.87s | `XXXAAA` | 3 | 3 |
| `MSG_Alien_Communication_S1_M5` | `Play_VO_Alien_Communication_S1_M5` | 30.69s | `XXAAA` | 3 | 2 |
| `MSG_Alien_Communication_S1_M6` | `Play_VO_Alien_Communication_S1_M6` | 39.55s | `XXAXAAA` | 4 | 3 |
| `MSG_Alien_Communication_S2_M1` | `Play_VO_Alien_Communication_S2_M1` | 17.94s | `XAXAXA` | 3 | 3 |
| `MSG_Alien_Communication_S2_M10` | `Play_VO_Alien_Communication_S2_M10` | 26.96s | `XAXXAX` | 2 | 4 |
| `MSG_Alien_Communication_S2_M11` | `Play_VO_Alien_Communication_S2_M11` | 42.98s | `XAXAXAXAXXX` | 4 | 7 |
| `MSG_Alien_Communication_S2_M2` | `Play_VO_Alien_Communication_S2_M2` | 34.78s | `XAAXAXA` | 4 | 3 |
| `MSG_Alien_Communication_S2_M3` | `Play_VO_Alien_Communication_S2_M3` | 23.04s | `XXAA` | 2 | 2 |
| `MSG_Alien_Communication_S2_M4` | `Play_VO_Alien_Communication_S2_M4` | 17.56s | `XAXA` | 2 | 2 |
| `MSG_Alien_Communication_S2_M5` | `Play_VO_Alien_Communication_S2_M5` | 18.62s | `XAXAXA` | 3 | 3 |
| `MSG_Alien_Communication_S2_M6` | `Play_VO_Alien_Communication_S2_M6` | 14.14s | `XAXAXA` | 3 | 3 |
| `MSG_Alien_Communication_S2_M7` | `Play_VO_Alien_Communication_S2_M7` | 37.96s | `XAXXAXAXA` | 4 | 5 |
| `MSG_Alien_Communication_S2_M8` | `Play_VO_Alien_Communication_S2_M8` | 38.27s | `XAXAAAXAX` | 5 | 4 |
| `MSG_Alien_Communication_S2_M9` | `Play_VO_Alien_Communication_S2_M9` | 28.95s | `XAXAXAXA` | 4 | 4 |
| `MSG_Alien_Communication_S3_M1` | `Play_VO_Alien_Communication_S3_M1` | 30.13s | `XAAXXXA` | 3 | 4 |
| `MSG_Alien_Communication_S3_M10` | `Play_VO_Alien_Communication_S3_M10` | 34.95s | `AAXAAXAX` | 5 | 3 |
| `MSG_Alien_Communication_S3_M2` | `Play_VO_Alien_Communication_S3_M2` | 25.17s | `AXAXAXXA` | 4 | 4 |
| `MSG_Alien_Communication_S3_M3` | `Play_VO_Alien_Communication_S3_M3` | 30.58s | `AXAXXAXAX` | 4 | 5 |
| `MSG_Alien_Communication_S3_M4` | `Play_VO_Alien_Communication_S3_M4` | 39.26s | `XAXAXAXAX` | 4 | 5 |
| `MSG_Alien_Communication_S3_M5` | `Play_VO_Alien_Communication_S3_M5` | 26.19s | `XAXAXAAX` | 4 | 4 |
| `MSG_Alien_Communication_S3_M6` | `Play_VO_Alien_Communication_S3_M6` | 37.12s | `AXAAAAXA` | 6 | 2 |
| `MSG_Alien_Communication_S3_M7` | `Play_VO_Alien_Communication_S3_M7` | 31.66s | `AXXXXAXA` | 3 | 5 |
| `MSG_Alien_Communication_S3_M8` | `Play_VO_Alien_Communication_S3_M8` | 32.84s | `XAXAXAX` | 3 | 4 |
| `MSG_Alien_Communication_S3_M9` | `Play_VO_Alien_Communication_S3_M9` | 28.60s | `XAXAAXA` | 4 | 3 |

### 3B. Other Mixed / Alien-Only Messages Outside `Alien/` (28 Messages)

| Category | Asset | Classification | Dur | Turns (`A`=ADA, `X`=Alien) |
| :--- | :--- | :--- | ---: | :--- |
| `MAM` | `MSG_AlienTech_AlienEnergy_Stage1` | `mixed_ada_alien` | 22.70s | `AAXX` |
| `MAM` | `MSG_AlienTech_DepotExpansion_01` | `mixed_ada_alien` | 32.02s | `AAXXA` |
| `MAM` | `MSG_AlienTech_DepotExpansion_02` | `mixed_ada_alien` | 26.73s | `AAXA` |
| `MAM` | `MSG_AlienTech_DepotExpansion_03` | `mixed_ada_alien` | 28.80s | `AAXXA` |
| `MAM` | `MSG_AlienTech_DepotExpansion_04` | `mixed_ada_alien` | 39.96s | `AAAXXAA` |
| `MAM` | `MSG_AlienTech_DimensionalDepot` | `mixed_ada_alien` | 31.41s | `AAAXX` |
| `MAM` | `MSG_AlienTech_ManualDepotUploading` | `mixed_ada_alien` | 35.27s | `AAAAXA` |
| `MAM` | `MSG_AlienTech_MercerSphere_Stage1` | `mixed_ada_alien` | 30.31s | `AAAXA` |
| `MAM` | `MSG_AlienTech_MercerSphere_Stage2` | `mixed_ada_alien` | 44.44s | `AAAAAAX` |
| `MAM` | `MSG_AlienTech_PortalPotty` | `mixed_ada_alien` | 14.64s | `AAX` |
| `MAM` | `MSG_AlienTech_PowerAugmenter` | `mixed_ada_alien` | 31.89s | `AXAAAXA` |
| `MAM` | `MSG_AlienTech_PowerMatrix` | `mixed_ada_alien` | 24.02s | `AAXAX` |
| `MAM` | `MSG_AlienTech_ProductionAmplifier` | `mixed_ada_alien` | 54.66s | `AAAXXXXAA` |
| `MAM` | `MSG_AlienTech_SAM` | `mixed_ada_alien` | 24.00s | `AAAX` |
| `MAM` | `MSG_AlienTech_SAMFluctuator` | `mixed_ada_alien` | 35.65s | `AAAAX` |
| `MAM` | `MSG_AlienTech_SAMReanimation` | `mixed_ada_alien` | 29.30s | `AAAXX` |
| `MAM` | `MSG_AlienTech_Somersloop_Stage1` | `mixed_ada_alien` | 28.35s | `AAAXA` |
| `MAM` | `MSG_AlienTech_Somersloop_Stage2` | `mixed_ada_alien` | 33.67s | `AAAAAX` |
| `MAM` | `MSG_AlienTech_UploadUpgrade_01` | `mixed_ada_alien` | 27.04s | `AAXXA` |
| `MAM` | `MSG_AlienTech_UploadUpgrade_02` | `mixed_ada_alien` | 20.83s | `AAXA` |
| `MAM` | `MSG_AlienTech_UploadUpgrade_03` | `mixed_ada_alien` | 26.73s | `AAXAXA` |
| `MAM` | `MSG_AlienTech_UploadUpgrade_04` | `mixed_ada_alien` | 24.74s | `AAXA` |
| `MAM` | `MSG_AlienTech__AlienEnergy_Stage2` | `mixed_ada_alien` | 25.91s | `AAXXA` |
| `PlayerActions` | `MSG_PlayerAction_Flush_MercerSphere_01` | `alien_only` | 5.30s | `X` |
| `PlayerActions` | `MSG_PlayerAction_Flush_MercerSphere_02` | `alien_only` | 4.00s | `X` |
| `PlayerActions` | `MSG_PlayerAction_Flush_MercerSphere_03` | `alien_only` | 5.00s | `X` |
| `PlayerActions` | `MSG_PlayerAction_Flush_Somersloop_03` | `alien_only` | 5.25s | `X` |
| `PlayerActions` | `MSG_PlayerAction_Flush_Somersloop_04` | `alien_only` | 4.78s | `X` |

---

## 4. Extra Non-`UFGMessage` UI/Cutscene Subtitle Assets

### `Widget_AudioMessage` (`FactoryGame/Content/FactoryGame/Interface/UI/Message/Widget_AudioMessage.uasset`)

- `TextBlock.Text`: `Full View (U)`
- `TextBlock.Text`: `Minimize View (U)`
- `TextBlock.Text`: `Skip (Enter)`
- `Widget_AudioMessage_C.Keybindings[0].HintText`: `Minimize`

---

## 5. Vertical Slice Verbatim Dump (`IntroSequence/`, `Onboarding/`, `Tier1/` — 16 Messages)

### `MSG_IntroSequence` (`IntroSequence`)
- **UE Object:** `/Game/FactoryGame/Narrative/IntroSequence/MSG_IntroSequence.MSG_IntroSequence`
- **Title (`mTitle`):** ``
- **Audio Event:** `NONE` (Duration: `N/A`)
- **Trigger (`None`):** `{}`

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | Separation from main transport complete. |
| 1 | 2.50 | `Sender_ADA_C` | Group 8 delivered to Callistian region. |
| 2 | 6.00 | `Sender_ADA_C` | All pioneers functional, initiating dispersion. |
| 3 | 10.00 | `(default)` |  |
| 4 | 13.00 | `(default)` | Attention pioneer. I am ADA, your personal instance of the Artificial Directory and Assistant. |
| 5 | 20.00 | `(default)` | Welcome to the FICSIT Incorporated Save the Day program. |
| 6 | 24.00 | `(default)` | A FICSIT pioneer has three core assignments: |
| 7 | 27.50 | `(default)` | Construct. All pioneers must follow FICSIT guidelines and instructions when constructing any building. |
| 8 | 35.00 | `(default)` | Automate. Every pioneer is responsible for setting up and managing efficient pipelines, outposts, and power infrastructure. |
| 9 | 43.50 | `(default)` |  |
| 10 | 44.50 | `(default)` | Explore & Exploit. FICSIT-selected planets are rich with resources suitable for direct use or further investigation. |
| 11 | 52.00 | `(default)` | Stay within your designated- |
| 12 | 53.50 | `(default)` | H E A R   O U R   S O N G |
| 13 | 55.50 | `(default)` | and that is why the world is counting on pioneers like you! |
| 14 | 59.00 | `(default)` | FICSIT: Short-term solutions to long-term problems. |
| 15 | 63.00 | `(default)` |  |
| 16 | 65.50 | `(default)` | Initiating planetfall… |
| 17 | 67.50 | `(default)` |  |
| 18 | 69.50 | `(default)` | Atmospheric entry in 3… |
| 19 | 71.80 | `(default)` | 2… |
| 20 | 72.80 | `(default)` | 1… |
| 21 | 75.00 | `(default)` | Beginning aeroassist. |
| 22 | 77.50 | `(default)` |  |
| 23 | 78.50 | `(default)` | Drag within acceptable parameters. |
| 24 | 82.00 | `(default)` |  |
| 25 | 88.00 | `(default)` | Descent phase begun. Decelerating. |
| 26 | 91.00 | `(default)` |  |
| 27 | 92.00 | `(default)` | Deploying parachute. |
| 28 | 95.50 | `(default)` | Deploying back-up parachute. |
| 29 | 98.50 | `(default)` | Skipping parachute. |
| 30 | 100.50 | `(default)` | Landing phase begun. Activating retropropulsion. |
| 31 | 105.00 | `(default)` |  |
| 32 | 120.00 | `(default)` | Touchdown. |
| 33 | 122.00 | `(default)` | Planetfall complete. |
| 34 | 123.50 | `(default)` | Drop-pod integrity: Nominal. |
| 35 | 126.00 | `(default)` | Omni-situational exploration suit: Nominal. |
| 36 | 129.00 | `(default)` | Pioneer: Acceptable. |
| 37 | 132.00 | `(default)` |  |
| 38 | 145.00 | `(default)` | Congratulations. You are the third in your region to survive planetfall. |
| 39 | 149.50 | `(default)` | Welcome to MASSAGE-2 (AB)b in the binary system of Akycha. |
| 40 | 156.00 | `(default)` | SIGNALS END OF SUBTITLE. DO NOT REMOVE. |

### `MSG_Onboarding_Completed` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_Completed.MSG_Onboarding_Completed`
- **Title (`mTitle`):** `Onboarding completed`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_Completed.Play_VO_Onboarding_Completed` (Duration: `38.57s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_OnboardingComplete.OS_OnboardingComplete"}`
- **Inbox Body (`mMessage`):** HUB Upgrade 6, landing platform hydraulics, completed. Freighter landing initialized.  Congratulations, you have completed Onboarding and achieved the absolute minimum skill level required of a FICSIT pioneer.  FICSIT looks forward to your future achievements, because a future with FICSIT is a future with you.  Tier 1 and 2 Milestones are now available in the HUB, and Biomass Burners can now be built individually.  Your first official objective is to initiate Project Assembly by building the Space Elevator.  This objective will take a significant amount of resources, so FICSIT recommends getting to work.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | HUB Upgrade 6, landing platform hydraulics, completed. Freighter landing initialized. |
| 1 | 6.40 | `Sender_ADA_C` | Congratulations, you have completed Onboarding and achieved the absolute minimum skill level required of a FICSIT pioneer. |
| 2 | 13.90 | `Sender_ADA_C` | FICSIT looks forward to your future achievements, because a future with FICSIT is a future with you. |
| 3 | 19.95 | `Sender_ADA_C` | Tier 1 and 2 Milestones are now available in the HUB, and Biomass Burners can now be built individually. |
| 4 | 26.60 | `Sender_ADA_C` | Your first official objective is to initiate Project Assembly by building the Space Elevator. |
| 5 | 32.60 | `Sender_ADA_C` | This objective will take a significant amount of resources, so FICSIT recommends getting to work. |

### `MSG_Onboarding_Dismantle` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_Dismantle.MSG_Onboarding_Dismantle`
- **Title (`mTitle`):** `Dismantle the Drop Pod`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_Dismantle.Play_VO_Onboarding_Dismantle` (Duration: `14.83s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_DismantleDropPod.OS_DismantleDropPod"}`
- **Inbox Body (`mMessage`):** Next objective: dismantle the Drop Pod. FICSIT Incorporated is cost-effective and efficient. We do not waste.  The Drop Pod will be recycled to construct the first stage of the Habitat and Utility Base, often referred to as the HUB.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | Next objective: dismantle the Drop Pod. FICSIT Incorporated is cost-effective and efficient. We do not waste. |
| 1 | 7.40 | `Sender_ADA_C` | The Drop Pod will be recycled to construct the first stage of the Habitat and Utility Base, often referred to as the HUB. |

### `MSG_Onboarding_Equip` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_Equip.MSG_Onboarding_Equip`
- **Title (`mTitle`):** `Equip the Xeno-Zapper`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_Equip.Play_VO_Onboarding_Equip` (Duration: `10.46s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_EquipXenoZapper.OS_EquipXenoZapper"}`
- **Inbox Body (`mMessage`):** First-contact safety tool supplied due to presence of alien megafauna.  Adhere to FICSIT procedure and equip the FICSIT Inc. Xeno-Zapper before leaving the drop zone.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | First-contact safety tool supplied due to presence of alien megafauna. |
| 1 | 4.30 | `Sender_ADA_C` | Adhere to FICSIT procedure and equip the FICSIT Inc. Xeno-Zapper before leaving the drop zone. |

### `MSG_Onboarding_HUB` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_HUB.MSG_Onboarding_HUB`
- **Title (`mTitle`):** `Build the HUB`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_HUB.Play_VO_Onboarding_HUB` (Duration: `13.36s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_BuildHub.OS_BuildHub"}`
- **Inbox Body (`mMessage`):** Next objective: use the Build Gun to construct the HUB. Iron is a base component necessary for all near-future progress,   so ensure you build the HUB close to Iron sources. FICSIT does not pay by the kilometer.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | Next objective: use the Build Gun to construct the HUB. Iron is a base component necessary for all near-future progress,  |
| 1 | 7.40 | `Sender_ADA_C` | so ensure you build the HUB close to Iron sources. FICSIT does not pay by the kilometer. |

### `MSG_Onboarding_HUB_Upgrade1` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_HUB_Upgrade1.MSG_Onboarding_HUB_Upgrade1`
- **Title (`mTitle`):** `HUB foundation built`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_HUB_Upgrade1.Play_VO_Onboarding_HUB_Upgrade1` (Duration: `17.07s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade1.OS_HubUpgrade1"}`
- **Inbox Body (`mMessage`):** HUB foundation built. The HUB Terminal and Crafting Bench are only the humble beginnings of a successful FICSIT pioneer,  but essential for the next steps of Onboarding. Once finished, the HUB will function as your base of operations.  Next objective: complete HUB Upgrade 1.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | HUB foundation built. The HUB Terminal and Crafting Bench are only the humble beginnings of a successful FICSIT pioneer, |
| 1 | 6.90 | `Sender_ADA_C` | but essential for the next steps of Onboarding. Once finished, the HUB will function as your base of operations. |
| 2 | 13.70 | `Sender_ADA_C` | Next objective: complete HUB Upgrade 1. |

### `MSG_Onboarding_HUB_Upgrade2` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_HUB_Upgrade2.MSG_Onboarding_HUB_Upgrade2`
- **Title (`mTitle`):** `HUB Upgrade 1 completed`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_HUB_Upgrade2.Play_VO_Onboarding_HUB_Upgrade2` (Duration: `19.23s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade2.OS_HubUpgrade2"}`
- **Inbox Body (`mMessage`):** HUB Upgrade 1, storage and frame, completed. Equipment like the Portable Miner can now be made in the Workshop.  Congratulations on completing your first Milestone, the first of many providing access to new recipes and technologies for the FICSIT mission.  Next objective: complete HUB Upgrade 2.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | HUB Upgrade 1, storage and frame, completed. Equipment like the Portable Miner can now be made in the Workshop. |
| 1 | 7.40 | `Sender_ADA_C` | Congratulations on completing your first Milestone, the first of many providing access to new recipes and technologies for the FICSIT mission. |
| 2 | 15.70 | `Sender_ADA_C` | Next objective: complete HUB Upgrade 2. |

### `MSG_Onboarding_HUB_Upgrade3` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_HUB_Upgrade3.MSG_Onboarding_HUB_Upgrade3`
- **Title (`mTitle`):** `HUB Upgrade 2 completed`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_HUB_Upgrade3.Play_VO_Onboarding_HUB_Upgrade3` (Duration: `27.12s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade3.OS_HubUpgrade3"}`
- **Inbox Body (`mMessage`):** HUB Upgrade 2, power and shell, completed.  The Smelter can turn raw ore such as Copper and Iron into ingots, and the Biomass Burner generates power when fueled.  Fun fact: most of the native flora and fauna is compatible with FICSIT technology.  Fueling the Biomass Burner with inappropriate materials will result in deductions or even cancellation of your yearly bonus.  Next objective: complete HUB Upgrade 3.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | HUB Upgrade 2, power and shell, completed. |
| 1 | 3.00 | `Sender_ADA_C` | The Smelter can turn raw ore such as Copper and Iron into ingots, and the Biomass Burner generates power when fueled. |
| 2 | 10.50 | `Sender_ADA_C` | Fun fact: most of the native flora and fauna is compatible with FICSIT technology. |
| 3 | 16.40 | `Sender_ADA_C` | Fueling the Biomass Burner with inappropriate materials will result in deductions or even cancellation of your yearly bonus. |
| 4 | 23.46 | `Sender_ADA_C` | Next objective: complete HUB Upgrade 3. |

### `MSG_Onboarding_HUB_Upgrade4` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_HUB_Upgrade4.MSG_Onboarding_HUB_Upgrade4`
- **Title (`mTitle`):** `HUB Upgrade 3 completed`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_HUB_Upgrade4.Play_VO_Onboarding_HUB_Upgrade4` (Duration: `27.93s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade4.OS_HubUpgrade4"}`
- **Inbox Body (`mMessage`):** HUB Upgrade 3, interior furnishing, completed. The Constructor can produce simple parts, and Power Poles allow for the expansion of the power grid.  When you make the inevitable mistake, FICSIT's dismantling feature is designed to salvage all resources used during construction  in line with our Zero-Waste Policy. We understand that FICSIT pioneers are only human and thus prone to error.  Next objective: complete HUB Upgrade 4.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | HUB Upgrade 3, interior furnishing, completed. The Constructor can produce simple parts, and Power Poles allow for the expansion of the power grid. |
| 1 | 9.60 | `Sender_ADA_C` | When you make the inevitable mistake, FICSIT's dismantling feature is designed to salvage all resources used during construction |
| 2 | 16.90 | `Sender_ADA_C` | in line with our Zero-Waste Policy. We understand that FICSIT pioneers are only human and thus prone to error. |
| 3 | 24.60 | `Sender_ADA_C` | Next objective: complete HUB Upgrade 4. |

### `MSG_Onboarding_HUB_Upgrade5` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_HUB_Upgrade5.MSG_Onboarding_HUB_Upgrade5`
- **Title (`mTitle`):** `HUB Upgrade 4 completed`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_HUB_Upgrade5.Play_VO_Onboarding_HUB_Upgrade5` (Duration: `35.07s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade5.OS_HubUpgrade5"}`
- **Inbox Body (`mMessage`):** HUB Upgrade 4, landing platform and utilities, completed.  Conveyor Belts connect the output of one building to the input of another, and transport resources.  Due to past incidents I have been asked to issue a clarification: Portable Miners, obviously, do not have a connection for Conveyor Belts.  There is nothing to suggest, visually or functionally, that they can be connected to Portable Miners.  If this is something you struggle with, do not worry. FICSIT has alternative uses for all their pioneers.  Next objective: complete HUB Upgrade 5.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | HUB Upgrade 4, landing platform and utilities, completed. |
| 1 | 4.20 | `Sender_ADA_C` | Conveyor Belts connect the output of one building to the input of another, and transport resources. |
| 2 | 10.40 | `Sender_ADA_C` | Due to past incidents I have been asked to issue a clarification: Portable Miners, obviously, do not have a connection for Conveyor Belts. |
| 3 | 19.20 | `Sender_ADA_C` | There is nothing to suggest, visually or functionally, that they can be connected to Portable Miners. |
| 4 | 25.30 | `Sender_ADA_C` | If this is something you struggle with, do not worry. FICSIT has alternative uses for all their pioneers. |
| 5 | 31.70 | `Sender_ADA_C` | Next objective: complete HUB Upgrade 5. |

### `MSG_Onboarding_HUB_Upgrade6` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_HUB_Upgrade6.MSG_Onboarding_HUB_Upgrade6`
- **Title (`mTitle`):** `HUB Upgrade 5 completed`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_HUB_Upgrade6.Play_VO_Onboarding_HUB_Upgrade6` (Duration: `36.96s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_HubUpgrade6.OS_HubUpgrade6"}`
- **Inbox Body (`mMessage`):** HUB Upgrade 5, power expansion, completed. The Miner, unlike Portable Miners, can be connected to Conveyor Belts and requires power to function.  Caution: as you expand, the energy demand of your production may exceed the capacity of your power grid.  The Onboarding program was established because FICSIT pioneers often experience memory issues after planetfall.  If you are experiencing nose bleeds, nausea, existentialism, or an itchy scalp, there is no need for concern. This should pass within 5-7 work days.  Next objective: complete HUB Upgrade 6.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | HUB Upgrade 5, power expansion, completed. The Miner, unlike Portable Miners, can be connected to Conveyor Belts and requires power to function. |
| 1 | 9.60 | `Sender_ADA_C` | Caution: as you expand, the energy demand of your production may exceed the capacity of your power grid. |
| 2 | 16.20 | `Sender_ADA_C` | The Onboarding program was established because FICSIT pioneers often experience memory issues after planetfall. |
| 3 | 23.40 | `Sender_ADA_C` | If you are experiencing nose bleeds, nausea, existentialism, or an itchy scalp, there is no need for concern. This should pass within 5-7 work days. |
| 4 | 33.60 | `Sender_ADA_C` | Next objective: complete HUB Upgrade 6. |

### `MSG_Onboarding_Landing` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_Landing.MSG_Onboarding_Landing`
- **Title (`mTitle`):** `Loading Onboarding`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_Landing.Play_VO_Onboarding_Landing` (Duration: `3.57s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_Landed.OS_Landed"}`
- **Inbox Body (`mMessage`):** Loading objective-based introduction... Begin Onboarding. 

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | Loading objective-based introduction... Begin Onboarding.  |

### `MSG_Onboarding_Scan` (`Onboarding`)
- **UE Object:** `/Game/FactoryGame/Narrative/Onboarding/MSG_Onboarding_Scan.MSG_Onboarding_Scan`
- **Title (`mTitle`):** `Gather Iron Ore`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/1-0_VO/Onboarding/Play_VO_Onboarding_Scan.Play_VO_Onboarding_Scan` (Duration: `12.72s`)
- **Trigger (`BP_CurrentOnboardingStepDependency_C`):** `{"mOnboardingStep": "/Game/FactoryGame/OnboardingSteps/OS_PickupIronOre.OS_PickupIronOre"}`
- **Inbox Body (`mMessage`):** Next objective: Use the Resource Scanner to find and collect additional Iron to be able to build the HUB.  If you can not find Iron, be assured scans of the planet have revealed sufficient Iron sources.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | Next objective: Use the Resource Scanner to find and collect additional Iron to be able to build the HUB. |
| 1 | 6.50 | `Sender_ADA_C` | If you can not find Iron, be assured scans of the planet have revealed sufficient Iron sources. |

### `MSG_Tier1_Schematic_1-1` (`Tier1`)
- **UE Object:** `/Game/FactoryGame/Narrative/Tier1/MSG_Tier1_Schematic_1-1.MSG_Tier1_Schematic_1-1`
- **Title (`mTitle`):** `Tier 1 - Base Building`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/ADA/Tiers/Play_VO_Tier1_Schematic_1_1.Play_VO_Tier1_Schematic_1_1` (Duration: `23.77s`)
- **Trigger (`BP_SchematicPurchasedDependency_C`):** `{"mSchematics": ["/Game/FactoryGame/Schematics/Progression/Schematic_1-1.Schematic_1-1_C"], "mRequireAllSchematicsToBePurchased": true}`
- **Inbox Body (`mMessage`):** Milestone reached. Several new structures are now available for improving factory organization.  Foundations provide a building grid, which makes it easier to manage placement of any structure.  In the event that you are experiencing amnesia for all events prior to planetfall,  be reassured that memories of beloved humans and/or animals would have only been distractions from your important mission.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | Milestone reached. Several new structures are now available for improving factory organization. |
| 1 | 5.80 | `Sender_ADA_C` | Foundations provide a building grid, which makes it easier to manage placement of any structure. |
| 2 | 11.50 | `Sender_ADA_C` | In the event that you are experiencing amnesia for all events prior to planetfall, |
| 3 | 16.60 | `Sender_ADA_C` | be reassured that memories of beloved humans and/or animals would have only been distractions from your important mission. |

### `MSG_Tier1_Schematic_1-2` (`Tier1`)
- **UE Object:** `/Game/FactoryGame/Narrative/Tier1/MSG_Tier1_Schematic_1-2.MSG_Tier1_Schematic_1-2`
- **Title (`mTitle`):** `Tier 1 - Logistics`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/ADA/Tiers/Play_VO_Tier1_Schematic_1_2.Play_VO_Tier1_Schematic_1_2` (Duration: `33.13s`)
- **Trigger (`BP_SchematicPurchasedDependency_C`):** `{"mSchematics": ["/Game/FactoryGame/Schematics/Progression/Schematic_1-2.Schematic_1-2_C"], "mRequireAllSchematicsToBePurchased": true}`
- **Inbox Body (`mMessage`):** Milestone reached. Conveyor Belts can now merge, split, and lift to save space and enhance the productivity of your factory.  FICSIT encourages you to consider investing in verticality when it comes to factory logistics.  If you feel stressed by this complexity, imagine yourself on the shore of a vast and calm ocean.  Breathe in. Visualize all the people relying on you.  The sea is made of billions of faces, each staring at you with hope and tears in their eyes.  Breathe out. Feel refreshed and focused on your duties.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | Milestone reached. Conveyor Belts can now merge, split, and lift to save space and enhance the productivity of your factory. |
| 1 | 8.12 | `Sender_ADA_C` | FICSIT encourages you to consider investing in verticality when it comes to factory logistics. |
| 2 | 14.10 | `Sender_ADA_C` | If you feel stressed by this complexity, imagine yourself on the shore of a vast and calm ocean. |
| 3 | 20.10 | `Sender_ADA_C` | Breathe in. Visualize all the people relying on you. |
| 4 | 23.70 | `Sender_ADA_C` | The sea is made of billions of faces, each staring at you with hope and tears in their eyes. |
| 5 | 29.40 | `Sender_ADA_C` | Breathe out. Feel refreshed and focused on your duties. |

### `MSG_Tier1_Schematic_1-3` (`Tier1`)
- **UE Object:** `/Game/FactoryGame/Narrative/Tier1/MSG_Tier1_Schematic_1-3.MSG_Tier1_Schematic_1-3`
- **Title (`mTitle`):** `Tier 1 - Field Research`
- **Audio Event:** `/Game/WwiseAudio/Events/VO/ADA/Tiers/Play_VO_Tier1_Schematic_1_3.Play_VO_Tier1_Schematic_1_3` (Duration: `35.44s`)
- **Trigger (`BP_SchematicPurchasedDependency_C`):** `{"mSchematics": ["/Game/FactoryGame/Schematics/Progression/Schematic_1-3.Schematic_1-3_C"], "mRequireAllSchematicsToBePurchased": true}`
- **Inbox Body (`mMessage`):** Milestone reached. Supply the Molecular Analysis Machine, referred to as the MAM, with local resources to research and develop new technologies.  Potential technologies include exploration tools, weapons, and factory buildings.  These are essential for maximizing your pioneer efficiency and alignment with FICSIT's core pillars: Construct, Automate, Explore & Exploit.  To advance FICSIT’s mission, all notable phenomena, resources, technology, or other influence, should be investigated  regardless of any perceived danger, as stated in the pioneer contract.

| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |
| ---: | ---: | :--- | :--- |
| 0 | 0.00 | `Sender_ADA_C` | Milestone reached. Supply the Molecular Analysis Machine, referred to as the MAM, with local resources to research and develop new technologies. |
| 1 | 9.00 | `Sender_ADA_C` | Potential technologies include exploration tools, weapons, and factory buildings. |
| 2 | 14.30 | `Sender_ADA_C` | These are essential for maximizing your pioneer efficiency and alignment with FICSIT's core pillars: Construct, Automate, Explore & Exploit. |
| 3 | 23.40 | `Sender_ADA_C` | To advance FICSIT’s mission, all notable phenomena, resources, technology, or other influence, should be investigated |
| 4 | 30.70 | `Sender_ADA_C` | regardless of any perceived danger, as stated in the pioneer contract. |
