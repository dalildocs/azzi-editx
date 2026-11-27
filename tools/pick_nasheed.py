#!/usr/bin/env python3
"""Random nasheed + random segment. Usage: pick_nasheed.py DURATION_SEC OUT.wav
Picks a random file from nasheeds/, a random start so that DURATION fits, writes OUT (ffmpeg), prints choice."""
import sys, os, random, subprocess, glob
D = os.path.dirname(os.path.abspath(__file__)) + '/../nasheeds/'
dur = float(sys.argv[1]); out = sys.argv[2]
files = [f for f in glob.glob(D + '*') if f.lower().endswith(('.mp3', '.wav', '.m4a', '.aac', '.ogg'))]
f = random.choice(files)
total = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
start = random.uniform(0, max(0, total - dur - 1))
subprocess.check_call(['ffmpeg', '-y', '-v', 'error', '-ss', f'{start:.2f}', '-i', f, '-t', f'{dur+1:.2f}', '-af', 'afade=t=in:d=1.5,afade=t=out:st=%.2f:d=2' % max(0, dur - 2), out])
print('nasheed', os.path.basename(f), 'start', round(start, 1))
