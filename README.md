# Azzi Editx toolkit (private)
Channel: Azzi Editx (@azzi.editx94, YouTube UCfkOyCj4jbSTcx86As4HczA). Pakistani YouTuber, Roman Urdu, short "hawala / expose / reply" Shorts, 9:16.
User speaks Roman Urdu, wants replies in Roman Urdu, does little himself, wants Claude to remember state and be careful. Plan: free Claude plan (limits!), no network for pip; GitHub release assets and github.com work.

## Folders
- expose_video/  v2 pipeline: user voiceover + book/photo "reference" beats (content.py sentences, timing6.py alignment, render.py/render2.py frames, sfx.py).
- reply_video/   v3/v4 pipeline: user screen-recorded clips (opponent / main / reference) with 1:1 stage, captions band, hook, stickers, grading (r3.py helpers, r4.py renderer, sfx3/4.py).
- asr/           wh.py/wh2.py = local Whisper-small ONNX runner (model from GitHub release sherpa-onnx `asr-models`, file sherpa-onnx-whisper-small; run with onnxruntime). Phrase-level timestamps only.
- inputs/        USER ka naya samaan (raw video, pics, locations.txt). Kaam ke baad pics assets/pics/ mein move.
- nasheeds/      user ke nasheeds (nasheed_01_own.mp3 ...). Naya nasheed yahin.
- assets/pics/   purani pictures (reuse): hadees scans (193, Tirmizi 257), kitab covers + marked pages, shrine, portraits. Sirf IMAGES yahan rehti hain; purani videos/voiceovers/locations.txt delete hoti hain.
- notes/PROGRESS_LOG.md  history of every version and error.

## Start of any new video (checklist)
1. Ask only what is truly missing. Otherwise decide, say the reading taken, and go.
2. Make a task list. Keep chat narration short. Reply in Roman Urdu.
3. Inputs: user sends files in chat (<=30 MiB), Drive folder (connector downloads only <=10 MB), or GitHub release/repo (large). Bash cannot reach vidIQ storage or Drive.
4. ALWAYS cut source clips with ffmpeg first (`-ss A -i src -t L -vf fps=30 -c:v libx264 -crf 12`) because Bandicam files are variable frame rate and OpenCV seeking is wrong. Read cut clips sequentially in Python.
5. Check the first frames of every cut (a previous video leaked 0.7 s of the wrong clip).
6. Transcribe: local Whisper-small (asr/wh2.py) for timing; get a second opinion from justtranscribe (upload audio mp4 to Drive, share anyone-with-link, transcribe_url, then delete transcript and trash the Drive file). Caption only what is reasonably certain; tell the user which spans have no caption. Never invent words for another person's speech.
7. Layout rules (user feedback): no top chips like "Engineer ka jawab", no channel/brand names of other channels (no "Muslim Today"), captions in a fixed safe band BELOW faces (never over faces), stickers off faces, reference clip = crop only the inner video with white border, centred; opponent/ref box inside the 1:1 area; "Azzi Editx" glass logo ONCE, centred, ~0.2 opacity, fixed; no red cross / dark cut-out over faces; hook in first 3 s; colour grading (S-curve, saturation, denoise, unsharp); SFX at cuts and keywords.
8. Audio: dialogue loudnorm about -15..-16 LUFS with light compression; nasheed -30 LUFS sidechain-ducked by voice; SFX volume 0.3; final alimiter 0.95 then volume 0.88.
9. Render ONCE after 5-8 debug stills (r4.py dbg t1 t2 ...). A 141 s 1440x2560 render takes about 21 min on 2 CPUs: do not redo casually. Output size for chat must be <=30 MiB (2-pass x264 ~1500 kbps).
10. Quality honesty: Bandicam sources were 776x440; upscaling cannot create detail. Ask user to record at 1080p+ and play the source at 1080p.
11. Deliver: video chat mein NAHI bhejna (user ka hukm, credit waste). Seedha GitHub ready/ mein push: video_NN_topic.mp4 (<=30 MiB) + video_NN_topic_HQ.mp4 (<95 MB; releases blocked). Chat mein sirf summary.
12. Publish only when user says publish. vidIQ MCP: vidiq_file_upload picker -> vidiq_social_post_draft_create (media uploadId) -> vidiq_social_post_publish. YouTube needs a one-time verification link the USER opens (tick all boxes). TikTok needs privacyLevel, allowComment, musicUsageConfirmed from the user. Instagram Reel needs business/creator account (connected). Check status with vidiq_social_post_status, do not republish.
13. Update notes/PROGRESS_LOG.md (and commit) at the end of every video.

## If the user gives a REAL video (own camera footage)
Cut/clean per steps 4-5, auto-level audio, caption with step 6, use reply_video/r4.py layout (stage = centre 1:1 crop of the subject; change crop centre in zoom_square) and keep original sound.
## If the user gives a VOICEOVER + pictures
Use expose_video/: write sentences in content.py, transcribe the voice (asr), build beats in render2.py (cover first, page flip, zoom to highlighted lines, picture per named person/word, animations matched to the spoken word), mix with nasheed and SFX.

## Never
Engr. Muhammad Ali Mirza clips were forbidden in the first (expose) video; later reply videos used them because the user supplied and asked. Do not use a friend's clips without his written/clear permission note. Sahih Muslim cover must not appear in a closing scene that calls Imam Muslim "our imam". No Urdu-script captions (no Nastaliq font available) unless a font is provided.


## Folder rule (user ka hukm)
User sirf inputs/ aur nasheeds/ mein daalta hai. Har video ke baad inputs/ ki pics ko assets/pics/ mein move karo (git mv), notes/PROGRESS_LOG.md update, commit, push. Agar user kuch input dena bhool jaye to assets/pics/ aur nasheeds/ se purana samaan khud uthao.

## Analytics seekh (Nov 2026)
IG Reels: shares aur pehle 2 s ka hook reach laate hain; skip rate 45-60% normal, 70% bura. Best: Imran Safdar be-niqab (111 shares), Mufti Rashid topics. Naya hook sawal/hairat wala, aakhir mein 'share karein' CTA. Video 9: IG 415, YT 125, TikTok 90 views.

## Nasheed rule
Har video mein nasheed RANDOM: `python3 tools/pick_nasheed.py DURATION out.wav` nasheeds/ se random file aur random hissa uthata hai (fade in/out ke saath). Phir -30 LUFS duck karo.

## ready/ folder
Har tayyar video ka <=30 MiB copy ready/video_NN_topic.mp4 mein push karo (chat mein bhejne ke bawajood). HQ master -> GitHub Release (file limit 100 MB). User yahin se download karta hai.


## Naya seekha (v12, Nov 2026) - lazmi rules
- Frames kam na hon: har 2-3 s mein NAYA visual. Jo cheez bolte hain uska visual lagao: hadees ki image (zoom + highlight line), 'research' = magnifier, 'chanda' = chanda box/sikke/notes/paison ki thailiyan, 'zaeef/hasan/mauzu' = stamp slam, 'narmi' = meter, 'kamzor sanad' = toota chain, 'dhoka' = warning, 'live' = play button, 'ghumana' = ghoomte teer, aakhir mein share icon. Yeh sab expose_video/icons5.py mein khud-drawn animated scenes hain.
- Emoji nahi (server par emoji font nahi, bina animation ke buray lagte hain). Naye icon ke liye icons5.py mein draw karo.
- Mixed type (opponent clip + VO + hawale): pehle 3.2 s hook jamay hue clip frame par, phir clip original awaz ke saath insert (VO ruka rehta hai), phir VO ke scenes (render5.py: SCENES list, vo time -> T()). Clip ka sirf andar wala player crop karo (screen recording ka browser hissa nahi). Jahan clip ki awaz saaf nahi wahan caption nahi.
- Pages: peeli hand wali line par camera zoom + highlight bar (HANDS dict, 5th value = bar height). Chhoti images ko 2x Lanczos + sharpen.
- Voiceover dheemi ho to loudnorm -15 + light compression; clip awaz bhi -15.
- Har video ke baad: purani locations.txt, clips, VO delete (git rm), pics assets/pics mein, __pycache__ commit mat karo (.gitignore hai), pehle git pull --rebase (dirty ho to stash).
- Naam wala label sirf jab pakka pata ho (portrait ki shakhsiyat clip wale se alag ho sakti hai).
