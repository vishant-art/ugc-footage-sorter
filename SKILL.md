---
name: ugc-footage-sorter
description: Sort the raw clips from a UGC or creator shoot into one folder per script (or per product), each with A-roll, Product shots and B-roll subfolders, so an editor can start cutting at once. Transcribes every clip and matches its speech to the scripts, flags close calls for a person to decide, and only copies files after the plan is checked. Use for "sort the shoot footage", "organise the raw clips", "match clips to scripts", "prep footage for the editor".
---

# UGC footage sorter

A creator shoot comes back as hundreds of clips with camera names like `C0754.MP4`. The editor's first day goes on working out which clip belongs to which script. This skill does that sorting from the audio: every talking clip is transcribed and matched to the script whose lines it contains. Clips without speech (product shots, B-roll) are listed for a person to place by eye.

## When to use

- A shoot with several scripts, one or more creators, and a few hundred clips.
- Footage sitting in a review tool (Frame.io, Drive, Dropbox) or on a local drive, unsorted.
- Before handing a shoot to an editor, or before you start editing it yourself (see [`talking-head-ad-edit`](https://github.com/vishant-art/talking-head-ad-edit)).

## Inputs you need

- The clips, downloaded locally with audio (see "Footage in a cloud review tool" below).
- The scripts, as a text or markdown file. Each script starts with a heading line, `## 01 Script name`, followed by the lines the creator says. The heading becomes the folder name.
- Any shoot notes: shooting order, outfit per script, which creator did which script. These settle many close calls faster than the transcript.
- `ffmpeg` and a speech-to-text tool (the `openai-whisper` command line tool works).

## Pick the folder rule first: by script or by product

**By script** when each script was shot as its own block and the lines clearly differ. This is the usual case.

**By product** when the scripts do not map cleanly to clips: the same lines were shot for several products, creators improvised, or the brand will cut ads per product. Then make one folder per product (or per design or colour), and put the product names and the words that identify each one under its heading in the scripts file.

Rule: **never put two products in one folder.** An editor building an ad for one product should find every clip for it in one place and nothing else.

Why: in one shoot, the scripts were written per theme but the creator used several product designs in each. Sorting by script left the editor hunting for one design across six folders. Re-sorting into one folder per design fixed it.

## Method

### 1. Get the clips with audio

Download full-quality files, or at least files with an audio track. Check one with:

```bash
ffprobe -v error -select_streams a -show_entries stream=codec_name -of csv=p=0 clip.mp4
```

No output means no audio. Low-resolution preview files from review tools often have none.

### 2. Transcribe every clip

```bash
scripts/transcribe.sh raw/ tx/            # writes tx/<clip>.txt for every clip
scripts/transcribe.sh raw/ tx/ medium     # better for mixed-language speech
```

It skips clips that already have a transcript, so you can re-run it after a break.

### 3. Match clips to scripts

```bash
python3 scripts/match_clips.py --scripts scripts.md --tx tx/ --out plan.csv
```

For each clip it scores how many of the transcript's words and word pairs appear in each script, and writes a plan:

| Column | Meaning |
|---|---|
| folder | best-matching script, `_unsure` if two scripts are close, empty if there was too little speech |
| subfolder | `A-roll` for talking clips; empty for clips you place by eye |
| role | `A-roll` or `check by eye` |
| score, runner_up, runner_up_score | how strong the match was and what came second |
| note | why a row needs a person |

Options: `--min-words 6` (fewer words than this means "check by eye"), `--margin 0.05` (how far ahead the best script must be).

### 4. Fix the plan by hand

Open `plan.csv`. For every `_unsure` and `check by eye` row:
- Look at the clip's thumbnail or first second.
- Use the shoot notes: shooting order and outfit are the fastest way to place a silent clip. Clips shot between two A-roll clips of the same script usually belong to that script.
- Fill `folder` and `subfolder` (`A-roll`, `Product shots` or `B-roll`).

Leave a row empty if you cannot tell. Empty rows are skipped, not guessed.

### 5. Apply

```bash
python3 scripts/match_clips.py --scripts scripts.md --tx tx/ --out plan.csv --apply --src raw/ --dest sorted/
```

The apply run reads your edited plan and does not re-match. It copies by default; add `--move` to move. It prints how many were placed and how many were skipped.

Result:

```
sorted/
  01 Morning routine/
    A-roll/  Product shots/  B-roll/
  02 Price comparison/
    ...
```

### 6. Write the editor sheet

One short table per folder: clip names in shooting order, the best take of each line (from the transcript), and anything the editor must know (a retake mid-clip, a fluffed line, a product shot that only works for one script). Count clips per folder and compare with the total so nothing is lost.

## Footage in a cloud review tool

If the footage lives in Frame.io or a similar tool:

- **Use the tool's official API or its own UI to create folders and move clips.** Avoid calling a tool's private internal endpoints from a script. They change without notice and can breach the tool's terms.
- **Low-resolution proxies often carry no audio.** In one review tool, the small preview MP4 was silent; the audio existed only in the player's streaming version, which loaded after opening the clip. Download originals for transcription when you can.
- **Some views load clips without allowing moves.** A flattened "all files" view may show everything but block moving. Open each folder instead.
- **Contact sheets help with silent clips.** Put the clip thumbnails on one image per folder and place product shots and B-roll from that.
- Keep any folder the crew made themselves (for example a separate camera's B-roll) as it is unless asked.

## Rules and why

- **Transcribe before sorting.** Thumbnails of one creator in one room all look alike. The words are the reliable signal.
- **Close calls go to a person.** A wrong folder is worse than an empty one: the editor trusts the folder and builds the ad on the wrong take.
- **Copy first, move later.** A copy can be checked and thrown away. A bad move in a shared tool is hard to undo.
- **One product per folder** (see above).
- **Count in and count out.** Clips in the source must equal clips placed plus clips skipped.

## Common traps

- Transcribing preview files that have no audio, then wondering why every clip says "check by eye".
- Scripts file without `##` headings, so every script merges into one.
- Re-running the matcher after editing the plan by hand, which overwrites the edits. Edit, then run only with `--apply`.
- Sorting by script when the brand will cut ads by product.
- Leaving camera-generated sidecar files (`.XML`, `.THM`) in the count. The matcher reads only transcripts and video files.

## Worked example

Example shoot: 5 scripts, 2 creators, one outfit per script, 300 clips.

- Transcribed all 300. 190 had 6+ words.
- Matcher: 172 placed with a clear lead, 18 `_unsure` (mostly the same opening line used in two scripts), 110 "check by eye".
- By hand: 16 of the 18 placed using outfit and shooting order; 2 left empty. 104 of the 110 placed as product shots or B-roll from contact sheets; 6 left empty (camera tests).
- Applied: 292 copied, 8 skipped. Editor sheet written with clip counts per folder.

## What good output looks like

- One folder per script (or per product), each with `A-roll`, `Product shots` and `B-roll`.
- No folder holds two products.
- The plan CSV kept next to the footage, so anyone can see why each clip went where it did.
- A count that adds up: placed plus skipped equals total.
- An editor sheet that names the best take of each line.
