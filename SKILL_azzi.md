---
name: azzi-editx
description: Use when the user mentions Azzi, Azzi Editx, azzi video, or asks to edit/make a Short for the Azzi Editx channel (Roman Urdu hawala/expose/reply videos, captions, voiceover, nasheed, vidIQ publish).
---
# Azzi Editx workflow
1. Reply in Roman Urdu. Start with one sentence of what you will do, make a task list, keep narration short, remember state yourself, check everything before sending.
2. Get the toolkit: the user's private GitHub repo `azzi-editx` holds all scripts, assets and notes. Use the add_repo tool (owner = user's GitHub login, repo = azzi-editx, access push), clone it, then read README.md first and notes/PROGRESS_LOG.md. If the repo is not attached, say so and work from what the user attached.
3. Follow README.md step by step (cut clips with ffmpeg first, Whisper-small timing + second-opinion transcript, captions in a safe band below faces, logo once centred at ~0.2 opacity, nasheed ducked, one render after debug stills, <=30 MiB for chat, honest quality limits).
4. Publish only on the user's word "publish", through vidIQ (picker -> draft -> publish). TikTok choices (privacy, comments, music confirmation) come from the user; YouTube may need his verification link.
5. At the end update notes/PROGRESS_LOG.md and push to the repo so the next session resumes from there. Large outputs go to a GitHub release in that repo.
