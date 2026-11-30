# Azzi Editx - progress notes (resume from here)
Memory tool is disabled for this account, so this file is the save point.

## Project
Short expose video (Imam Muslim / Abu Yazid / Attar Tazkiratul Auliya / Fatawa Razviya / Mufti Hanif). 1080x1920, 30fps, user voiceover + Roman Urdu captions, nasheed-style bg, HD.
## Files
- Work dir: /tmp/claude-0/-home-claude/4f892c08-9fb2-56f8-81d0-00589b8d9628/scratchpad/v2/
  - content.py (script sentences + asset paths), timing3.py -> timing3.json (caption alignment), render.py (v1 base), render2.py (v2 beats renderer)
  - `python3 render2.py beats` works; `dbg t1 t2..` writes d2_<t>.png; `full out.mp4` full render
- Delivered v1: /home/claude/azzi_video_1_hd.mp4 + azzi_video_1_captions.srt
## Status
- render2.py written, timeline OK, NOT yet visually checked, NOT yet fully rendered.
- vidIQ music job: job_725d7d2f-a76d-40ae-9fb7-39ba2868924e (25 credits spent, balance 60). Bash has no download access to URLs.
## Next steps
1. dbg frames at 2,8,17,21,24,27,30,33,38,43,46,50,56,60,66,68,71,75,80,84,88 -> fix bugs
2. full render in background, mix voice (-16 LUFS) + music ~-18dB, <30MiB, SRT, send
3. Fetch Drive "AZZI EDITX/vid 1" assets (pics HD) and use them.
## User feedback to satisfy
More visuals (pic per named word), cover/title first then zoom to marked lines, no Sahih Muslim at closing, HD pics, nasheed, word-synced animations.
- User: nasheed chor do (pad use karo), Roman Urdu mein baat karo, user kuch nahi karega; sab khud karo.
- plate overlap fixed; full render started -> silent2.mp4 (v2 dir)

## Update (Drive Vid 1 fetched)
- Drive folder Vid 1 id 1jOfYiye8VMrWai9nRq1Rt2LnbwGPX_mH. Downloaded (new, better res) to /root/.claude/projects/-home-claude/4f892c08-9fb2-56f8-81d0-00589b8d9628/tool-results/:
  - mcp-Google_Drive-blob-1795603704040-wbr73z.jpg = Sahih Muslim cover 470x650 (USE as cover_mus)
  - mcp-Google_Drive-blob-1795603704170-hnmziy.jpg = shrine 473x422 (replace IMG_SHRINE, 8x upscale no longer needed)
  - mcp-Google_Drive-blob-1795603701321-a742ma.jpg = "SAHIH MUSLIM Hadees 193a/b/e" ref
- Mufti Hanif clip (Drive id 1zyIcSTDuOvAQNaa3agvEA4FN77z6KSRi, 87MB, use 0:10-0:55) CANNOT be downloaded (connector limit 10MB). Need user to upload in chat (trim to ~45s) .
- Music: skip nasheed link (user said leave it); use synthesized pad.
- User wants replies in Roman Urdu and for me to remember state myself.
render started silent2.mp4 in v2 dir (log full.log)

## DONE v2: azzi_video_2_hd.mp4 sent (26MiB, synth pad audio, no Mufti Hanif clip/photo). Next: user feedback.
v3: added hanif.png portrait beat_person, flag moved, page larger; rendering silent3.mp4 then mux same as v2 (see mux cmd in history: loudnorm voice + sine pad)
v4 sent: fixed Tazkira cover crop (504..720) + portrait overlap
v5 sent: thumb+rafzi pic, tazkira line highlights, overlaps fixed
v6: Hadees193 scene + nasheed (user mp3, ducked) mixed. Pending: ASR word timings via vidiq transcribe_media (needs user upload via vidiq_file_upload picker of video w/ voice)

## ASR attempt: vidIQ transcribe_media NOT available on this account (tried, 0 credits). Temp Drive file trashed. Alternative: user exports auto-captions SRT (CapCut/YouTube Studio) -> I align frames to it. Current best = azzi_video_6_hd.mp4 (timing3.json estimated).

## ASR tries: vidIQ transcribe_media unavailable; justtranscribe gives only ~15s windows (no word timing) -> useless for sync (timing5.py anchored attempt gave nonsense, discarded; keep timing3.json). transcribe-so MCP tools not visible (not connected). Voice transcript confirms script wording OK. Temp Drive file trashed, justtranscribe transcript deleted. Next: need word-level timings (transcribe-so connect, or user's CapCut/YT SRT).
v7: timing6.json (Whisper-small onnx segment anchors from GitHub sherpa-onnx model; scripts in scratchpad/asr/wh.py + v2/timing6.py), render.py now loads timing6.json
v8 sent: render.py SENTS now uses unit word times (timing6.json, Whisper-anchored); extra 'Ek aur Sufi Buzurg' beat
v9 = v8 + sound effects (sfx.py -> sfx.wav, mixed -13dB, ducked by voice)

## PUBLISH PLAN (user will say "publish" ~9pm PKT 2026-11-26; on that word publish IMMEDIATELY, no more questions)
- Video: azzi_video_9_hd.mp4, vidIQ uploadId 23405ef4-8f70-4d5f-bcc2-8b5607fb0184 (call vidiq_video_upload for fresh videoUrl). NOTHING published/scheduled yet.
- YouTube channel UCfkOyCj4jbSTcx86As4HczA (connected, canPublish). Instagram platformAccountId 30364390319828057 (@azzi.editx94, connected). TikTok NOT connected.
- YT title: "Abu Yazid Bastami Aur Ala Hazrat Ka Jhoot? Exposed by Engineer Muhammad Ali Mirza"; Public; not made for kids; Urdu; category Education.
- YT description/tags/IG caption: as written in chat (description includes old video link https://www.youtube.com/shorts/Py9OHo45Dlc; tags include engineer muhammad ali mirza etc.).
- IG caption: "Sufi Buzurg Ba Yazid Bastami aur Ala Hazrat ka jhoot? Hawale khud dekhein. 👇 / Exposed by Engineer Muhammad Ali Mirza / Full hawale video mein screen par. / #AzziEditx #EngineerMuhammadAliMirza #Urdu #TazkiratulAuliya #FatawaRazviya #reels"
- Reply in Roman Urdu. Free plan: no scheduled tasks.

## PUBLISHED 2026-11-26 ~20:30 PKT (all public, comments on)
- YT https://www.youtube.com/watch?v=prhaYliHkoM | IG https://www.instagram.com/reel/DgNbQxJhd6s/ | TikTok https://www.tiktok.com/@azzi.editx94/video/7712502840752672006
- All 3 accounts connected in vidIQ (YT UCfkOyCj4jbSTcx86As4HczA, IG 30364390319828057, TikTok _000YPSKqv-4TM95f5gJN0swaTU5RvkPo3Po). User confirmed nasheed is their own. User must pin comments manually.
- Next: user asked for next video topic ideas.

## NEW VIDEO (2026-11-27): Drive folder 2 (id 11OYQq_wTjQShQNNgZi02CtKIk32RDiuf)
- locations.txt in Drive is EMPTY (0 bytes); the user pasted its content in chat: MY video "bandicam 2026-11-27 01-21-57-937.mp4" (Drive id 1cpVd54suRfxXmGH3S5_Gs08BqOuISjME, 31.9MB) use 0:10-2:08; inside it a reference video at 1:03-1:33 must be set properly (user: maybe it says stop/next); OPPONENT video "bandicam 2026-11-27 01-25-36-567.mp4" (id 1hvWBj0_zyA0c1l9PTNCO9-M35MxZHKgC, 12.7MB) use 0:31-0:54.
- Layout wanted: 9:16, my (real) video frozen as background while opponent video plays inside a 1:1 box in front (like sample image); captions, animations, sound effects, boost low audio, old nasheed (nasheed.wav in scratchpad v2), brightness/contrast enhance, as high-res (1080x1920 or 2K) as possible.
- BLOCKER: Drive connector refuses >10MB downloads; both videos too big -> asked user to attach in chat (trim/compress).

## v10 reply video DONE & sent (2026-11-27): /home/claude/azzi_video_10_reply.mp4 (141 s, 1080x1920, 27MiB). Scripts: scratchpad/v3/r3.py (renderer), sfx3.py, seg{0-3}.mkv (CFR clips cut with ffmpeg; cv2 seeking on VFR bandicam files is WRONG, always cut with ffmpeg first), mix4.wav.
- Order: Mufti Tariq Masood clip (opp 31-55.3) -> Mirza 10.7-64 (Mufti frame until 10.67!) -> ref clip 64.6-94.6 (Muslim Today) -> Mirza 94.6-128.
- Captions only where Whisper-Urdu was reasonably clear; uncaptioned: Mirza ~43.5-48, 53-55 (src), ref 64.6-94.6 all, 102.5-107, 110-112.9, 116-125.8.
- Final 2-pass 1450k encode to fit under 30MiB.

## v11 (2026-11-27 13:xx): user feedback on v10 -> new renderer scratchpad/v3/r4.py (imports r3). Layout: 1:1 stage at y=380, captions over blurred band (books), opp/ref box inside square (ref = inner crop x221-701,y60-330 with white border), NO top chips, NO "Muslim Today" name, centred low-opacity (0.2) "Azzi Editx" watermark, grading LUT, hook text first 3.6s, sticker pops, flash cuts, 1440x2560 crf16 render -> v3/hq.mp4 (audio mix5.wav, sfx4.py). Captions improved via justtranscribe 2nd opinion (temp Drive file trashed, transcript deleted).
- Deliver: HQ file to Drive (folder 2 id 11OYQq_wTjQShQNNgZi02CtKIk32RDiuf or root), plus <=28MB preview in chat via 2-pass 1450k.
- v11 sent: /home/claude/azzi_video_11_2K_small.mp4 (1440x2560, 29.6MiB). 93MB HD master at /home/claude/azzi_video_11_HD_1440x2560.mp4 (cannot be sent: 30MiB chat limit; Drive create_file also limited to 10MB). Reflect border fix for streaks done.

## LESSONS (user feedback after v11, 2026-11-27)
- Captions must NOT overlap faces (v11 captions/band climbed into Mirza's face area); keep text in a fixed safe band below face, never over the face; stickers also off faces.
- Quality still judged low (source only 776x440): don't oversell "2K"; offer honest limits up front. Ask user for higher-res source if they have it (Bandicam record at full-screen/1080p).
- Check for mistakes BEFORE sending: play-through frame review at many points, caption/face overlap, cut frames (bandicam VFR: cut with ffmpeg first), sizes.
- Save credits/limit: avoid repeated full renders (each ~20min); fix everything in one pass; test dbg frames first; don't over-narrate.
- Big files: chat <=30MiB, Drive connector <=10MB each way, Bash can't reach vidIQ storage (storage.googleapis.com 403). Only route: user connects GitHub (gh not linked) -> release assets; or user shares link on an allowed host. vidiq_file_upload picker used for user->vidIQ only.

## v12 (2026-11-29): Tirmizi "hasan" reply, voiceover + hawale + opponent clip
- Input: 1080p screen recording (opp clip, 39 s; player area crop=1216x718 at x309,y267), VO wav 93.7 s, 8 pics, locations.txt (use clip 0:10-0:21 and 0:27-0:34).
- Renderer: expose_video/render5.py (hook 3.2 s on frozen clip frame -> clip 18 s with own audio inserted at VO 3.2 -> VO scenes: portrait, shrine, covers, page zoom with highlighted hand-marked line). Work dir had oppAB.mp4 (cropped cut clips concat), pics/. Render 1440x2560 took ~12 min.
- Audio: VO + clip loudnorm -15, nasheed (random, -30 LUFS, silent during clip, ducked), sfx4 style, alimiter 0.95, volume 0.88.
- Captions: VO from Whisper-small + justtranscribe (agree). Clip captions only 0-3.7 s and 14-18 s (middle unclear, uncaptioned). VO says "Imam Zaili" for Nasbur Raya (Whisper), "Imam Zahabi" for Mizan.
- Portrait pic (blue turban) is NOT the man in the clip; shown unlabeled.
- Output: ready/video_12_tirmizi_hasan.mp4 (28.4 MiB), HQ 66 MiB 1440x2560 master ready/video_12_tirmizi_hasan_HQ.mp4 (releases blocked in this session type).
- Used inputs moved to assets/pics and assets/clips.

## v12b (2026-11-29): same video, more visuals (user feedback: "frames kam hain")
- Added expose_video/icons5.py: hand-drawn animated icon scenes (no emoji font): ZAEEF stamp, jawab-nahi bubble, HASAN stamp+tick, CHANDA box/coins/notes/bags, RESEARCH magnifier+X, SAKHT->NARM meter, broken chain (KAMZOR SANAD + MAUZU stamp), 3 KAMZORIYAN, DHOKA warning, hawale fan, LIVE YOUTUBE, BAATEIN GHUMANA, SHARE.
- New real image: assets/pics/hadees ibn masood tirmzi 257.jpeg (zoom + highlight on "Imam Tirmizi kehte hain ... hasan" line).
- Render pipeline unchanged (render5.py, V5 work dir with oppAB.mp4 + pics/). Old clips/VO/locations deleted from repo on user's request (oppAB must be re-cut from a new source if re-rendering).
- Delivered ONLY via GitHub ready/ (not chat) to save credits: ready/video_12_tirmizi_hasan.mp4 (28.5 MiB) and _HQ.mp4 (65 MiB).
- User rule: after each video delete old locations.txt/videos/voiceovers; keep images in assets/pics.

## Cleanup (2026-11-29): videos ready/ se hata di (user ne download kar li), SKILL_azzi.md aur __pycache__ hata diye, .gitignore add, README mein naye rules. Note: .git history ~247 MB (purani videos); history rewrite sirf user ki ijazat se.

## v13 (2026-12-01): expose "jis baat par jahil kaha, dost ne wohi kahi" (reply_video/r13.py)
- Inputs (locations.txt): bandicam 21-19-39 7-13 s (larke ka sawal), bandicam 21-21-13 3.04-9.04 (molvi ka jawab), rewind animation, ssstik 19-29 s, WhatsApp 12-23 s (dost ki baat). User: NASHEED NAHI, funny SFX; crop chehre par; grading; awaz balance.
- Naya renderer reply_video/r13.py: pure ffmpeg + numpy (python3 -I r13.py WORK CLIPDIR stage1|cap|dbg|mux). Clips pehle ffmpeg se CFR cut (c1..c4.mp4). Funny SFX numpy se: record scratch, tape rewind sweep, dun-dun-duuun, boing, pop, sad trombone. Final loudnorm -14 LUFS.
- Crops: screen-recording clips player area x238 y208 991x556; boy/molvi ke liye wide shot par 400px square crop; c3 576 square top; c4 360 square (x285,y400) taake dusre channel ka logo/naam crop se bahar rahe (source par burned "What!!" overlay rehta hai).
- Captions Roman Urdu, Whisper-small + justtranscribe dono ka agree; timing Whisper phrase-level (andaza), c2 ke beech ka hissa (qabr mein taqatein) aur c1 ke aakhri 0.3 s uncaptioned.
- Output 36 s: ready/video_13_molvi_jahil_dost.mp4 (27 MiB) + _HQ.mp4 (48 MiB, 1440x2560). Source 576p/720p hone se HD asli nahi.
- Whisper model ab bhi GitHub release (sherpa-onnx asr-models) se curl ho jata hai (640 MB, ~1 min).

## v13b (2026-12-01): user feedback
- Title c3 par naam: "Barelvi firqay ke Mufti Sammar Attari" (user ka diya naam; source clip par label "Mufti Samar abbas" tha - mismatch, user se confirm). "galiyon wali sarkar" wala jumla NAHI lagaya (kisi naam wale shakhs par saboot ke baghair ilzam).
- Logo ab frame ke beech (y~1490, alpha .24, size 130), chehre/aankhon se neeche (anti-chori).
- Molvi par 1.8 s freeze: dimaag se line -> PROCESSING box, progress bar 99% par atka, "Not responding...", RGB glitch, hang buzz + error beeps (r13.py D=1.8).
- HD: cas sharpen + crf 13 (HQ 70 MiB, 1440x2560); source phir bhi 576p-720p, asli HD nahi. Total 37.8 s.
- v13c: logo chehre par aa raha tha (user ne bataya) -> ab stage ke neeche wale kinare par (y~1722, size 110, alpha .28), chehre/dadhi se door. Lesson: logo kabhi stage ke andar chehre/dadhi/aankhon par nahi; border par rakho.
