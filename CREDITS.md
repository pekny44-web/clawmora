# Credits and third-party material

The MIT licence in LICENSE covers the code (engine/, scripts/, tester/openclaw/) and the documents written for this
project. The material below keeps its own licence.

| Material | Where | Licence / terms |
|---|---|---|
| Caveat Brush, Kalam (Google Fonts) | fonts/ | SIL Open Font License 1.1 (fonts/OFL.txt) |
| Permanent Marker (Google Fonts) | fonts/ | Apache License 2.0 (fonts/LICENSE-Apache.txt) |
| Oswald (Google Fonts) | engine/fonts/Oswald-var.ttf | SIL Open Font License 1.1 (text: fonts/OFL.txt) |
| Special Elite (Google Fonts) | engine/fonts/SpecialElite-Regular.ttf | Apache License 2.0 (text: fonts/LICENSE-Apache.txt) |
| 100STYLE motion capture (Mason, Starke, Komura, 2022) | mocap/100style/ | credit as the authors ask for creative or commercial work: "The 100STYLE Dataset - Ian Mason" (ianxmason.github.io/100style) |
| Universal Animation Library clips (Quaternius) | mocap/ual/ | CC0 |
| Map data: Natural Earth 1:10m v5; Berlin Wall 1989 (Senate of Berlin, via npm berlin-wall-shape 1.0.1) | engine/data/geo_coldwar.json (built by scripts/build_geo.py) | public domain; Datenlizenz Deutschland - Zero 2.0 |
| Character and vehicle reference sheets | postavy-vozidla/ref_*/ | generated with ChatGPT (OpenAI) by the author, used as drawing references |
| OpenShell provider profile | tester/openclaw/anthropic-profile.yaml | Apache License 2.0, Copyright NVIDIA Corporation (header kept) |
| Narration voice: Kokoro-82M (hexgrad) via kokoro-onnx | tester/episodes/tom-ella/voice.wav | Apache 2.0 model weights |
| Demo video music: "Gentle documentary bed" (OpenFilm library, music/gentle-documentary-bed-f9987b) | demo video only, not in the repo | CC0-1.0 |

Not included: the Adobe Mixamo clips the engine can also read (`mixamo:` prefix). Their terms allow sharing the raw
files inside a project team only, so they are not in this repository or its history.

Models used by the agent: Anthropic Claude Opus 5.5 and Claude Sonnet 5.5 through the Anthropic API.
Other AI tools used by the author outside the agent run: Claude (Anthropic) for the setup, the task files and the engine
additions; ChatGPT (OpenAI) for the reference sheets and, as the assistant called "Astra" in the logs, the pilot's sets;
Meta AI (Meta), called "Muse" in the logs, for the character reference sheets.
Sandbox: NVIDIA OpenShell 0.1.12. Agent runtime: OpenClaw 2026.12.16 with @openclaw/openshell-sandbox.
