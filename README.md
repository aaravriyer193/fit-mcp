<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo-dark.svg">
    <img src="brand/logo.svg" alt="F.I.T." width="260">
  </picture>
</p>

<p align="center"><b>Does the story fit?</b><br>Tools that let an AI agent test whether a photo, video, voice note, message or link is what it claims to be.</p>

F.I.T. (Fake Intelligence Toolkit) is an [MCP](https://modelcontextprotocol.io) server. Your agent works out what a piece of media claims. F.I.T. runs the checks, and fixed rules decide the verdict, so the agent can't make one up.

> **Research preview.** Findings are leads, not proof. No verdict ever means "real".

## Install

You need [uv](https://docs.astral.sh/uv/) and ffmpeg. Built and tested on an Apple silicon Mac. Reading signs works only on a Mac, and Linux and Windows are untested.

```bash
git clone https://github.com/aaravriyer193/fit-mcp
cd fit-mcp
uv run fit-setup
```

Setup downloads about 200 MB of models, plus about 480 MB for speech. Add `--no-speech` to skip the speech model.

**Claude Code:** open it in this folder and approve the `fit` server. **Other MCP apps:** use this, with your own path:

```json
{
  "mcpServers": {
    "fit": { "command": "uv", "args": ["run", "--quiet", "--directory", "/path/to/fit-mcp", "fit-mcp"] }
  }
}
```

Then ask: *"Use F.I.T. to check photo.jpg. The post says it was taken in Dubai Marina today at 5 pm."*

## Tools

| Group | Tools |
|---|---|
| Run a case | `open_case` `add_claims` `suggest_checks` `find_place` `add_observation` `add_web_finding` `weigh_evidence` `write_report` `delete_case` |
| Time | `check_sun` `check_weather` |
| Source | `check_file_info` `check_content_credentials` `compare_copies` |
| Look | `check_ai_image` `read_signs` |
| Listen | `check_ai_voice` `transcribe` `find_sounds` `find_audio_cuts`\* `find_tones`\* |
| Links | `check_website_age` `check_copycat_address` `check_reported_site` `find_related_sites` |

\* Experimental. Never counts against a claim.

## Verdicts

- **Impossible:** an exact check disagrees, and a person confirmed the measurements. Only the sun check can do this today.
- **Doesn't add up:** one strong clue disagrees, or weak clues of two different kinds do.
- **No conflict found:** two different kinds of check agree with the claim, at least one of them strongly, and nothing disagrees. This is not "real".
- **Not enough to tell:** anything else.

The full flow is in [FLOW.md](FLOW.md).

## How well it works

Scores are on cases kept out of training and tuning, except where noted. "Caught" includes weak warnings.

| Check | Tested on | Fakes caught | Real ones wrongly flagged |
|---|---|---|---|
| AI voice, WhatsApp quality¹ | 1,979 AI clips, 518 real | 94% | 0% |
| AI image, good quality | 195 AI, 320 real | 94% (86% strong) | 4% (0.6% strong) |
| AI image, chat-app quality | same | 83% (70% strong) | 2% (0% strong) |
| Phishing name, normal site | 4,000 scam, 4,000 honest | 47% | 2% |
| Phishing name, free hosting | 4,000 scam, 206 honest | 66% | 4% |
| Pasted patch in a photo² | 44 real photos | 100% | 0% |
| Cut in a recording² | 13 real clips | 100% | 0% |
| Day or night² | 73 dated photos | 86% | 4%, from wrong camera clocks |
| Weather | airport reports, 12 airports | 31% to 81% by type | under 1% |

¹ The warning limits were changed once after a first look at these clips, so this may be slightly high. The real clips are Arabic, Hindi and Urdu, from a collection partly used in training. With a completely new source of real voices, expect about 2% false weak warnings on average. The worst source tried gave 14%, and audiobooks the AI clips were cloned from gave far more.<br>
² Not tuned, so there was no separate practice half. The patches and cuts were made by script.

**Other results:** sun position within 0.02° of NASA JPL. 7% of words wrong on 20 English clips. 11 of 12 signs read, including Arabic and Thai. The right sound in the top five 75% of the time. All 5 deliberately broken content credentials caught, and none of the genuine ones called altered.

**Famous past fakes, nothing tuned on them:** 6 of 7 AI pictures caught, including three of the 2023 "Trump arrest" images. The Pope in a puffer jacket got only a weak warning, and the 2025 Hollywood sign wildfire hoax was missed. All 6 real photos were left alone. Of 4 historic edits, it found Lincoln's head on Calhoun's body and missed the other 3.

## What it can't do yet

- **Detect face swaps or lip-sync fakes.** This is the biggest gap. Help is welcome.
- Judge AI voices speaking Arabic, beyond one built-in Mac voice, or transcripts in Arabic. Neither has been properly tested.
- Catch scam sites with ordinary names.
- Rely on `find_related_sites`. It uses crt.sh, which is often down.

## Privacy

Files stay on your computer, in `cases/`, until you use `delete_case`. Some checks look things up online: place names (OpenStreetMap), coordinates and dates (Open-Meteo), and website names (rdap.org, crt.sh). F.I.T. never opens the websites it checks. The AI agent you connect may send what it reads to its own provider.

F.I.T. checks claims. Please don't use it to find, follow or name private people. It does not guess ethnicity, religion or nationality.

## Memory

About 130 MB at rest. Heavy checks run one at a time in a separate process that ends when they finish. Peaks: speech 1.1 GB, AI voice 620 MB, everything else under 400 MB.

## Licences

The code is [MIT](LICENSE). The models and services have their own terms:

- **`models/ai_voice.npz` is for non-commercial use only (CC BY-NC 4.0).** It was trained partly on [MLAAD-tiny](https://huggingface.co/datasets/mueller91/MLAAD-tiny), which is CC BY-NC. It also used [garystafford](https://huggingface.co/datasets/garystafford/deepfake-audio-detection), [ElevenLabs v4 Voice Acting](https://huggingface.co/datasets/guey-khala-mari/ElevenLabs_v4_VoiceActing) and [FLEURS](https://huggingface.co/datasets/google/fleurs) (all CC BY 4.0), and a LibriSpeech sample.
- `voice_features_int8.onnx`: the first nine layers of Meta's [XLS-R 300M](https://huggingface.co/facebook/wav2vec2-xls-r-300m) (Apache 2.0), converted and shrunk.
- `ai_image.onnx`: [CommunityForensics-DeepfakeDet-ViT](https://huggingface.co/buildborderless/CommunityForensics-DeepfakeDet-ViT) (MIT).
- `yamnet.onnx`: [YAMNet](https://huggingface.co/zeropointnine/yamnet-onnx) (Apache 2.0).
- `models/site_names.npz`: trained on [Phishing.Database](https://github.com/Phishing-Database/Phishing.Database) (MIT), the [Tranco](https://tranco-list.eu) list and public GitHub homepages.
- Weather data from [Open-Meteo](https://open-meteo.com), free for non-commercial use. Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.

## Develop

```bash
uv run pytest
```

`research/` holds the training and scoring scripts as they were run. They need data that isn't included, and some expect a sister project's folder, so treat them as a record rather than a one-command rebuild. Scores are in `results/`.
