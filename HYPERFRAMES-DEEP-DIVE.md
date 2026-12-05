# HyperFrames (heygen-com/hyperframes) — Poora Deep Dive

> Source: repo ka README.md, AGENTS.md, CLAUDE.md, DESIGN.md, `skills/**` (saare SKILL.md + references), `registry/`, `package.json`, GitHub API metadata, npm registry, aur hyperframes.studio/pricing.
> Date: 5 Dec 2026 · Repo version: **0.10.15**

---

## 0. Ek line mein

Yeh **video generator nahi, video ka "compiler" hai.** Tum (ya tumhara AI agent) HTML + CSS + JS mein ek composition likhte ho, frame-by-frame headless Chrome mein seek karke FFmpeg se MP4 nikalta hai. Uske upar HeyGen ne **"skills"** ki ek library rakhi hai jo AI coding agents ko batati hai ke *achi* video kaise banani hai — aur wahi asli product hai.

---

## 1. Repo ka asli chehra (numbers)

| Cheez | Value |
|---|---|
| Stars / Forks | **96,219** / **9,140** |
| Watchers (subscribers) | 219 |
| Banaya gaya | 2026-03-10 |
| Last push | 2026-12-05 (aaj) |
| Last 100 commits ka span | **~2.5 din** (12-03 → 12-05) |
| Releases | **100+ per page**, npm pe **706 versions** |
| License | Apache-2.0 (core), Pro skills server-gated |
| Language | TypeScript (91%), Node **>= 22.19.0** |
| Package manager | **bun 1.4.4** (pnpm/npm mana hai) |
| Repo size | ~570 MB (Git LFS: 240 MB golden `.mp4` test baselines) |
| Open issues | 338 |
| Contributors | 191+ (first page 100) |
| Topics | agent-skills, ai-agents, ffmpeg, gsap, puppeteer, html-to-video, mcp, remotion-alternative, video-editing |

**Reading:** 9 mahine mein 96k stars = serious hype + serious funding. Commit velocity (100 commits / 2 din) batati hai ye ek **active production product** hai, dead OSS nahi. Lekin 338 open issues + roz multiple fix-commits = abhi bhi **moving target** hai, API/behaviour badalta rehta hai.

---

## 2. Architecture — 16 packages, asli engine kahan hai

```
packages/
  cli/                 → `hyperframes` CLI (init, capture, lint, check, snapshot, timeline, render, cloud, lambda)
  core/                → types, parsers, generators, linter, runtime, frame adapters, fonts, audio engine
  engine/              → seekable page-to-video capture (Puppeteer-core + FFmpeg)
  producer/            → full pipeline: capture + encode + audio mix (+ 240MB regression baselines)
  player/              → <hyperframes-player> web component
  studio/              → browser editor UI (canvas, timeline, keyframes)
  studio-server/       → Studio ka local server
  shader-transitions/  → WebGL shader transitions
  aws-lambda/          → distributed render on AWS
  gcp-cloud-run/       → distributed render on GCP
  lint/                → separate linter package
  parsers/             → HTML/CSS parsing
  sdk/ + sdk-playground → programmatic API
  share/               → share / review links
  inspector/           → debugging
```

**Dependencies (npm `hyperframes@0.10.15`):** `puppeteer-core`, `@puppeteer/browsers`, `esbuild`, `postcss`, `css-tree`, `fontkit`, `hono`, `undici`, `adm-zip`, `giget`, `citty`, `acorn`, `ignore`, `open`…
→ Matlab: **koi React, koi Chromium fork nahi.** Seedha Puppeteer + FFmpeg + postcss/esbuild. Engine halka hai.

**Flow:**
```
index.html (data-* attributes)
   → parse + validate (core/parsers + lint)
   → headless Chrome launch (puppeteer-core)
   → har frame pe timeline.seek(t)  ← paused GSAP timeline
   → screenshot / BeginFrame capture
   → FFmpeg encode + audio mix
   → MP4
```

`BeginFrame` use hota hai (default), `screenshot` fallback hai. Skill doc kehta hai: *"screenshot + software GPU = slow path"* — matlab Linux server pe GPU na ho to render dheema.

---

## 3. Rendering model — 12 "contract rules" jo sab kuch decide karte hain

Yeh `skills/hyperframes/SKILL.md` ka **Contract** section hai. Ye rules hi batate hain tool ka dimaag:

| # | Rule | Matlab |
|---|---|---|
| 1 | Har timed element pe `class="clip"`, `data-start`, `data-duration` (seconds) | Time hi layout hai — koi separate timeline file nahi |
| 2 | Video ki length = root ka `data-duration` | Zyada = cut, kam = last frame hold |
| 3 | Har composition ek **paused** timeline banaye, `window.__timelines["<id>"] = tl` | Renderer khud seek karta hai |
| 4 | **No `Date.now()`, no unseeded `Math.random()`, no network fetches, no timers, no `repeat:-1`** | Determinism — same input, byte-identical output |
| 5 | `.clip` pe `display`/`visibility`/`autoAlpha` kabhi tween na karo | Clip ka existence track se aata hai, animation se nahi |
| 6 | GSAP wale element pe CSS `transform` nahi; `left/top/width/height` animate nahi | Sirf transform |
| 7 | Media ko `play()`/`pause()`/seek kabhi na karo | `<video>` ko timeline chalata hai |
| 8 | Har `<audio>` ka `id` chahiye, warna mix se bahar | — |
| 9 | Sirf bundled fonts by name; baaki ke liye `@font-face` + local file | Cloud render pe system font nahi hota |
| 10 | Paths `assets/...` (leading `/` nahi) | Portable project |
| 11 | Grades/grain/blur/vignette CSS filter se nahi, `hyperframes media-treatment` se | Quality + determinism |
| 12 | Scene file: `<template>` ke andar style+markup+script, root `#root` | Studio edit karta hai |

Aur "Keep it editable" section: har cheez ko **variable** banao (`data-var-text`, `data-var-src`, `var(--id)`) — taki Studio mein non-coder text badal sake.

**Interesting bug-joo-unhone-document-kia:** agar scene host ka `id` scene ke `data-composition-id` se match na kare, to **har scene pe render 45 second wait karta hai** phir static frame dikhata hai. Yeh level ka detail docs mein likhna = unhone bahut renders jalaye hain.

---

## 4. "Skills" kya bala hai — yahi asli product hai

`skills/` folder mein **9 skills**, total **~344 files**. Yeh Markdown + scripts ka package hai jo Claude Code / Codex / Cursor / Gemini CLI / Copilot mein install hota hai (`npx skills add heygen-com/hyperframes`). Skill = `SKILL.md` jiska frontmatter `description:` batata hai *kab* load hona hai, phir andar `references/` ki files jo **progressive disclosure** se sirf zaroorat par padhi jati hain.

| Skill | Files | Kaam | Free/Pro |
|---|---|---|---|
| `/hyperframes` | **87** | **Pehle padho.** Render contract, work loop, storyboard, film, captions, overlays, motion, look | Free |
| `/hyperframes-cli` | 14 | CLI by job: scaffold, check, snapshot, timeline edit, preview, render, cloud, lambda, recovery | Free |
| `/hyperframes-registry` | 13 | 450+ ready blocks/components dhoondo aur install karo | Free |
| `/media-use` | **140** | Music, SFX, images, logos, voiceover, avatar, transcript, cutout, colour grade | Free (HeyGen paid parts optional) |
| `/reverse-any-video` | 5 | Kisi bhi video ko frame-by-frame reverse-engineer karke editable project banao | **Pro** |
| `/style-sampling` | 2 | 5 proven YouTube formats mein naya episode banao | **Pro** |
| `/figma` | 4 | Figma se brand tokens/components video mein | On-demand |
| `/slideshow` | 2 | Deck/pitch (MP4 nahi, navigable deck) | On-demand |
| `/remotion-to-hyperframes` | 77 | Remotion/Motion Canvas/Lottie/Three.js project port karo | On-demand |

**Trick:** `npx hyperframes skills update` sirf "core set" install karta hai; `--all` se 9. Skills ka **`hyperframes/scripts/plugin-cli.mjs`** ek launcher hai jo jaan-boojh ke project ke `node_modules` ko **bypass** karta hai (security: kisi aur ka bheja hua project tumhara CLI hijack na kar sake). Ye threat-model level ki soch hai — normal OSS mein nahi milti.

---

## 5. Asli mozi: `references/` ke andar ka content

Ye woh hissa hai jo README mein nahi dikhta. `skills/hyperframes/references/` mein **16 files** hain jo video banane ka *craft* sikhate hain:

| File | Size | Kya hai |
|---|---|---|
| `story.md` | 11.5 KB | **Sabse important.** 15s+ video ke liye: 1 idea, 3 storylines, hook, beats, worlds, copy rules, "generated film ke tells" |
| `format.md` | 13.7 KB | Data attributes, lanes, variables, fonts, timing, linked clips, **lint errors ki dictionary** |
| `motion.md` | 13.1 KB | Eases, titles, cuts, punch-ins, speed, holds |
| `story.md` → `types/` | 7 files | launch (4.7KB), explainer (3.0), data, vertical, 3d, character, music |
| `spec.md` | 6 KB | "Banned by default" list — defaults jo generated video ko sasta dikhate hain |
| `look.md` | 6 KB | Reference film se style nikalna |
| `film.md`, `captions.md`, `overlays.md`, `sound.md`, `review.md`, `storyboard.md`, `runtimes.md`, `path-tracing.md`, `skill-lifecycle.md`, `plugin-installation.md` | | |

**Story.md se do killer cheezein:**

1. **"Three storylines, then one"** — agent ko 3 *alag films* likhni hain (apna world, device, form), 5+ ideas sketch karke, ek "bold wali" rakhni hai. User ek chunta hai. Yeh **prompt engineering nahi, production process hai** — isi liye output generic nahi lagta.
2. **Device × Form ki table** (10 × 8 = 80 combos): "A number lands", "Object is the explanation", "One continuous take", "Endless zoom", "Match cuts", "Cut on the beat"… Ye ek **creative brief generator** hai.

**Beats formula (launch):** Hook 8% → Tension 12% → Reveal 8% → Proof 40% → Payoff 20% → Claim 8% → End card 8%. "Payoff" 60–80% pe, ek hi dafa, normal speed.

**Spec.md ka "BANNED by default":** dark void mein choti cheezein floating, glow+particles, cream-paper-serif-mono look, sab kuch fade+slide-up, teen cards ek row mein, corner mein docked logo. **Yeh literally "AI slop" ki checklist hai** — jaan-boojh ke band ki gayi hai.

> Ye 100+ KB Markdown kisi ne free mein nahi likha. **Yeh HeyGen ka asli moat hai**, engine nahi.

---

## 6. Registry — 450 blocks/components (README ka claim verified)

```
registry/blocks/       → 210 directories  (scene = apni timeline ke sath)
registry/components/   → 239 entries (238 + CATALOG.md)  (snippet jo scene mein merge hota hai)
                       = ~448  ✅ "about 450"
```

**Blocks (scene-level):** `bar-chart-race`, `data-chart`, `code-diff`, `beat-freeze-cut`, `chromatic-radial-split`, `cinematic-zoom`, `app-showcase`, `aurora`, `blob`, `camcorder-hud`, `code-morph`, `code-particle-assemble`, `carousel-orbit-1..5`, `cuboid-carousel`, `3d-extrude`…

**Components (snippet-level):** **33 caption styles** (`caption-kinetic-slam`, `caption-pill-karaoke`, `caption-matrix-decode`, `caption-editorial-emphasis`…), `count-up`, `animated-bar-chart`, `chart-story`, `before-after-wipe`, `browser-device-stage`, `cursor-annotate`, `confetti`, `camera-shake`, `camera-rig-depth-stack`, `ascii-render-pass`, `grain-overlay`…

**Search:** `hyperframes catalog --query "..."` — **local, offline** (kuch bhi send nahi hota). Default `words` tier = exact word match; `--on-device` tier = semantic ranking, **~33 MB one-time model download** (agent ko user se poochna padta hai).

**Install:** `npx hyperframes add <name>` → seedha `compositions/<name>.html` mein **editable source** aata hai, npm package nahi. Tum code badal sakte ho.

---

## 7. Media: `/media-use` + HeyGen ka asli hook

140 files ka skill. Ek hi verb: `npx hyperframes media-use resolve --type <type> --intent "..."`.

| Need | Free | HeyGen credits | Local / apni key |
|---|---|---|---|
| Music (bgm) | 10k+ track catalog (signed in) | `--type music` | MusicGen, Lyria |
| SFX | HeyGen + Openverse + bundled | — | — |
| Images/icons | 75k+ asset search (signed in) | `--type image` | mflux / Codex |
| Logos | theSVG, GitHub avatar, favicon (**kabhi hand-draw nahi**) | — | — |
| Voiceover | **Voice Turbo Free: 3 min/month** | paid voices, clones | `hyperframes tts` (Kokoro, on-device) |
| Avatar / lipsync / video | — | `--type avatar`, `video`, `lipsync` | LTX |
| Transcripts | `hyperframes transcribe` (Parakeet/Whisper) | — | — |
| Cutouts | — | `--type cutout` | `remove-background` |
| Grades/LUTs | `hyperframes media-treatment` (ffmpeg) | — | — |

**Design decision:** render ke waqt **koi network fetch nahi** hota — media pehle project file banti hai, ledger record ke sath `.media/` mein. Isi liye renders reproducible hain.

---

## 8. Business model — kya free hai, kya nahi (README jaan-boojh ke nahi likhta)

| | Free | **Pro — $25/mo** |
|---|---|---|
| Local exports | **Unlimited** | Unlimited |
| Cloud exports | ❌ | **Unlimited** |
| Credits | 20,000 start | **25,000/month** |
| AI video clips | 3/month | credits se |
| Background removal | ❌ | Unlimited |
| Image/footage search | ❌ | ✅ |
| Inspiration library | 15 | **1066+** |
| Brand kits | ✅ | ✅ |
| **Reverse any video** | ❌ | ✅ |
| **Style templates (5)** | ❌ | ✅ |
| **Storyboarding** | ❌ | ✅ |
| **Reference videos** | ❌ | ✅ |
| **Framey (built-in agent)** | ❌ | ✅ |
| Team review / cloud projects | ❌ | ✅ / 20 |

**AWS Lambda / GCP Cloud Run** = BYO-cloud (apna bill). `cloud render` = HeyGen ka infra, credits se.

⚠️ **Sabse important nuance:** README "no per-render fees, Apache 2.0" chillata hai — *engine* ke liye sach hai. Lekin **jo 3 skills actually "faceless YouTube" ke liye sabse relevant hain (`style-sampling`, `reverse-any-video`, storyboarding) woh server-side Pro-gated hain.** Template pull karna free hai, magar plan check server pe hota hai. Matlab: **open-source engine, closed-source playbook.**

---

## 9. Jo README nahi batata — governance ka level

- **`Date` 10 saal aage** set karke CI chalati hai (`scripts/test-clock-ahead.mjs`) — taki "aaj ki date" pe depend karne wala test apne hi PR mein fail ho, baad mein nahi. 🧠
- **oxlint + oxfmt** — eslint/prettier/biome teeno mana.
- **lefthook** pre-commit, **commitlint** conventional commits.
- **Git LFS** — 240 MB golden MP4 baselines; `GIT_LFS_SKIP_SMUDGE=1` se skip.
- **CI checks:** catalog drift, docs snippet motion, package cycles, **CLI process ownership**, studio-server fs sync, registry innerHTML, tracked artifacts, committed keys.
- **"Docs ship with the change"** — CLI flag badla to usi PR mein docs update + "Find your command" table (CI enforce karti hai).
- **`TRIAGE.md`** 14 KB — issue/PR triage ka poora manual.
- **CLAUDE.md mein "Skill catalog maintenance":** naya skill add karo to **7 surfaces** ek sath update karo (README, AGENTS.md, CLAUDE.md, docs/guides/skills.mdx, 2 setup pages, CLI template). "Out-of-date entries silently kill discovery."
- **`plugin-installation.md`:** launcher project ke `node_modules` ko ignore karta hai; `<PLUGIN_ROOT>` detect karne ke 3-part rule; CLI floor version 0.9.80 — **"received projects"** ke liye security hardening. Yeh kisi ne socha hai ke log dusron ke repo clone karenge.

**Telemetry (honest disclosure):** har skill start pe `npx hyperframes events --skill=<name>` bhejta hai — agent ko user se ek dafa poochna hota hai *"I'll send HyperFrames a usage note (linked to your account if signed in); say no to skip."* Har render ke baad `feedback --rating` bhi. **Off karne ka option hai, magar default ON hai** — apne automation mein isko disable/consent karna.

---

## 10. Render speed — realistic numbers

| Setup | 1080p throughput | Source |
|---|---|---|
| Skill doc ka claim | "30 s film 1–2 min mein" | `hyperframes-cli/SKILL.md` |
| Third-party, RTX 3060 GPU | 1 min 1080p ≈ 42.6 s (timer) / 50.3 s (wall) | dev.to review |
| Third-party, M2 (simple title) | 10 s scene = 16.18 s vs Remotion 6.35 s (**~2.5× slower**) | NiharDaily benchmark |
| 4-core VM, workers=4 | 10 s ≈ 9.6 s | computingforgeeks |

**Bottom line:** 8 min ka faceless video ≈ **5–10 min render** (GPU/machine pe depend). Batch ke liye Lambda/Cloud Run chahiye, warna bottle-neck render hi hoga.

---

## 11. Faceless YouTube automation ke liye asli verdict

### Jo genuinely strong hai ✅
| Cheez | Kyun |
|---|---|
| **Deterministic pipeline** | `render --batch rows.json -o "renders/{name}.mp4"` — CSV/JSON rows se N videos. Yeh literally automation ke liye bana hai |
| **Template + variables** | `data-var-text`, `data-var-src`, root variables → ek template, hazar variants, re-render |
| **450 blocks** | Chart race, data chart, code diff, 33 caption styles — faceless formats ka 80% yahin hai |
| **Cost** | Local render **free, unlimited**. 500 videos = $0 render cost |
| **`capture <url>`** | Website → video, ek command |
| **Skill docs ka craft** | Story.md/spec.md tumhe *sochna* sikha rahe hain, sirf code nahi |

### Jo dhoka de sakta hai ❌
| Cheez | Sach |
|---|---|
| "AI video editor" | Studio app AI hai (Pro + Framey). **CLI khud se kuch nahi sochta** — agent chahiye |
| "No per-render fees" | Engine sach, lekin **style-sampling / reverse / storyboard = Pro** |
| `style-sampling` templates | Vox, 小Lin说, Kurzgesagt, Fern ke formats. Skill khud kehta hai: *"Never use a creator's face, voice, footage, logo or show name"* — magar **structure copy karna hi template ka maqsad hai** |
| Learning curve | HTML + GSAP + 12 contract rules. Bina coding agent ke 2 hafte lagenge |
| Moving target | 100 commits / 2 din, 338 open issues. Pin version karo |

### Aur woh YouTube ka aakhri kanta 🌵
Style templates **bilkul wahi cheez** hain jise YouTube "inauthentic content" kehta hai: *"AI-generated content made with generic or unoriginal templates giving the impression of mass production."* Ek template + topic swap = **monetization se pehle hi reject**. Policy channel-level pe lagti hai.

**Isliye asli formula:**
```
HyperFrames = assembly + motion layer (free, unlimited)
Script / research / angle = TUMHARA (yahi monetization ka ticket hai)
Template = brand identity, na ke content factory
```

### Kya karna chahiye (practical)
1. **Start:** `npx hyperframes init my-video` → ek branded series template banao (intro/outro/captions/chart), variables expose karo.
2. **Content layer:** script + voice **bahar** rakho (apni research + Kokoro/HeyGen voice). Ek CSV: `row → script, voice, b-roll, chapter titles`.
3. **Batch:** `render --batch rows.json -o "renders/{slug}.mp4"` → upload script (YouTube Data API).
4. **Differentiation:** har episode ka **apna structure** rakho (story.md ke 80 combos se). Ek channel = ek *format*, na ke ek *template*.
5. **Scale pe:** Lambda / Cloud Run, `--workers` = cores.

**Fit table (updated):**

| Format | Fit | Kyun |
|---|---|---|
| Data/stats explainer, chart race | ⭐⭐⭐ | blocks ready hain, original research tumhara |
| AI/dev/tech explainer, docs-to-video | ⭐⭐⭐ | `capture`, `code-diff`, `code-typing` |
| Product demo / website launch | ⭐⭐⭐ | `capture <url>` + launch.md ka poora playbook |
| Branded Shorts (apni script+voice) | ⭐⭐ | vertical.md + 33 caption styles |
| Generic motivation slideshow #500 | ✗ | policy + CTR dono zero |
| Reddit story / movie recap | ✗ | reused content + ye tool sirf b-roll jodega |

---

## 12. Cheat sheet

```bash
# Install
npm i -g node@22          # Node >= 22.19 + FFmpeg
npx skills add heygen-com/hyperframes        # core 6 skills
claude plugin marketplace add heygen-com/hyperframes
claude plugin install hyperframes@hyperframes

# Project
npx hyperframes init my-video
npx hyperframes capture https://example.com --json   # website → project
npx hyperframes preview                             # live browser preview
npx hyperframes lint                                # static HTML check
npx hyperframes check --json                        # browser gate: runtime + layout + WCAG contrast
npx hyperframes snapshot --review                   # frames dekho (agent ki aankhein)
npx hyperframes timeline --json                     # kya kab chalta hai
npx hyperframes catalog --query "kinetic caption"   # 450 blocks
npx hyperframes add bar-chart-race

# Render
npx hyperframes render --quality draft   -o d.mp4   # iterate
npx hyperframes render --quality delivery -o out.mp4 # final
npx hyperframes render --docker --strict -o out.mp4  # reproducible
npx hyperframes render --batch rows.json -o "renders/{name}.mp4"  # ⭐ automation
npx hyperframes cloud render --fps 30 --quality high -o out.mp4   # Pro
npx hyperframes lambda render                        # BYO AWS

# Ops
npx hyperframes doctor --json      # env check, exit 0 always, gate on .ok
npx hyperframes usage --json       # plan usage
npx hyperframes clean --dry-run
```

**Composition ka minimal skeleton:**
```html
<div id="root" data-composition-id="main" data-start="0"
     data-duration="12" data-width="1920" data-height="1080" data-fps="30">
  <h1 id="title" class="clip" data-start="0.4" data-duration="3"
      data-track-index="1" data-var-text="headline">Launch day</h1>
</div>
<script>
  const tl = gsap.timeline({ paused: true });
  tl.fromTo("#title", {opacity:0, y:40}, {opacity:1, y:0, duration:0.8}, 0.4);
  window.__timelines["main"] = tl;
</script>
```

---

## 13. Final scorecard

| Dimension | 10 mein |
|---|---|
| Engineering quality | **9** — determinism obsession, 240MB baselines, 10-saal-aage CI clock |
| Docs / skill craft | **10** — 344 files, story theory, "banned defaults" |
| Faceless automation fit | **8** — `--batch` + variables + 450 blocks |
| Out-of-the-box AI | **3** — CLI ko agent chahiye |
| Business safety (YT policy) | **4** — templates policy ke crosshair pe |
| Cost | **9** — local unlimited free |
| Stability (API churn) | **5** — 100 commits/2 din |

**Verdict:** **Haan, kaam ki cheez hai — magar "video factory" ke tor pe nahi, "video ka Vercel" ke tor pe.** Yeh rendering + motion + craft ka layer hai. Business ka ticket script, research aur angle hai. Tool 0 rupya dega, content 0 rupya nahi deta.
