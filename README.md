# ugc-footage-sorter

Sort raw shoot clips into folders by script or product using transcripts, with a hand-checked plan before any file moves.

A Claude Code skill. It is part of [cosmisk-skills](https://github.com/vishant-art/cosmisk-skills), a set of skills for running Meta ads for D2C brands. The lessons come from Smashed, our performance marketing agency. Published by [Cosmisk](https://cosmisk.com).

## Install

```bash
git clone https://github.com/vishant-art/ugc-footage-sorter ~/.claude/skills/ugc-footage-sorter
```

Start a new Claude Code session and the skill loads. To use it in one project only, clone it into that project's `.claude/skills/` folder.

## Needs

- Python 3 (standard library only) for the matcher.
- ffmpeg and the openai-whisper command line tool for transcribing clips (`brew install ffmpeg`, `pip install openai-whisper`). Whisper downloads its model on first use. The first run below does not need it.
- The clips downloaded with their audio track (preview files from review tools often have none) and the scripts in one text file, each starting with a `## Script name` line.

## First run

Give the matcher two scripts and three short transcripts, no video needed:

```bash
mkdir -p tx
printf '## 01 Morning routine\nI start every morning with two pumps of this serum on damp skin.\n\n## 02 Price comparison\nMy old cream cost three times as much and did half the job.\n' > scripts.md
echo "I start every morning with two pumps of this serum on damp skin" > tx/C0001.txt
echo "my old cream cost three times as much and did half the job honestly" > tx/C0002.txt
echo "okay so" > tx/C0003.txt
python3 ~/.claude/skills/ugc-footage-sorter/scripts/match_clips.py --scripts scripts.md --tx tx/ --out plan.csv
```

It prints "3 clips -> plan.csv" with one clip in each script folder and one "(by eye)". `plan.csv` puts C0001 under "01 Morning routine", C0002 under "02 Price comparison", and marks C0003 "check by eye". On a real shoot, transcribe the clips first with the skill's `transcribe.sh` (needs Whisper), or tell Claude "sort the shoot footage in raw/ against scripts.md".

## Inside

- `SKILL.md`: the method and the rules, with the reason for each.
- `scripts/`: helper scripts. Run any of them with `--help` first.

## Use with care

Read the rules in SKILL.md and check what Claude produces before you use it. Example numbers are labelled as examples. Nothing here promises a result.

## Licence

MIT. See [LICENSE](LICENSE).
