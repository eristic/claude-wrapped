# Claude Wrapped

A year-in-review of your **claude.ai chats**, shared on LinkedIn as a slideshow. Inspired by [coding-wrapped](https://github.com/senlindesign/coding-wrapped), but about everything you used Claude for, not just coding.

<img src="docs/preview.png" alt="Claude Wrapped title slide" width="320">

## Requirements
- Python 3.9+ (standard library only)
- [Claude Code](https://claude.com/claude-code) to run the skill. You can also run the scripts by hand and write `insights.json` yourself.
- A claude.ai data export

## What you get
Eight 1080×1350 slides:

1. Intro
2. Conversations, messages and active days
3. **Total generated words read**, with reading hours and how many novels that equals
4. When you use Claude: peak-hour persona and messages per month
5. **Top Prompt**
6. **Top 5 commands to get your AI to behave**
7. **Probable job title**
8. Summary and #ClaudeWrapped

## How it works

| Step | Who | What |
|---|---|---|
| Stats | `build_stats.py` | Parses your claude.ai export and counts things. Standard-library Python, no network. |
| Insights | Claude, following `SKILL.md` | Reads local snippets and picks the top prompt, the behave commands and the job title, then writes the LinkedIn caption. Redacts names and secrets. |
| Deck | `render.py` + `template.html` | One self-contained HTML page. Includes **Download PDF for LinkedIn** and **Copy caption**. |

All output goes to `~/.claude-wrapped/<year>/`. `sample.json` (raw snippets) stays local and never goes into the deck.

## Use it

1. Export your data: claude.ai → Settings → Privacy → **Export data**. Wait for the email and download the zip.
2. Install the skill (once):
   ```bash
   ln -s "$PWD/skills/claude-wrapped" ~/.claude/skills/claude-wrapped
   ```
3. In Claude Code: **"Build my Claude Wrapped from ~/Downloads/<export>.zip"**
4. In the page that opens, click **Download PDF for LinkedIn** and **Copy caption**.
5. On LinkedIn: Start a post → **Add a document** → upload the PDF → paste the caption → Post.

### Run the scripts by hand
```bash
python3 skills/claude-wrapped/scripts/build_stats.py export.zip --year 2026
# write ~/.claude-wrapped/2026/insights.json (see tests/fixtures/insights.sample.json)
python3 skills/claude-wrapped/scripts/render.py ~/.claude-wrapped/2026
```

## Privacy
- Your export is read on your machine only. The scripts make no network calls.
- `stats.json` holds counts and nothing else. `sample.json` holds short snippets so Claude can write the insights, and it never goes into the deck.
- `SKILL.md` tells Claude to leave names, emails, companies, URLs and secrets out of the slides and the caption. It also shows you the insights to edit before rendering.
- Before you post, read every slide. It's your data going on LinkedIn.

## Develop
```bash
python3 tests/make_fixture.py   # regenerate the synthetic export
python3 skills/claude-wrapped/scripts/build_stats.py tests/fixtures/conversations.sample.json --out /tmp/cw
cp tests/fixtures/insights.sample.json /tmp/cw/insights.json
python3 skills/claude-wrapped/scripts/render.py /tmp/cw
```
To restyle, edit the CSS variables at the top of `skills/claude-wrapped/assets/template.html`; `--accent` is the one brand color. Each slide is a small function in the `slides` array of the same file.

The PDF button loads html2canvas 1.4.1 and jsPDF 2.5.1 from cdnjs. Offline, use **Print → Save as PDF**, which uses the same 1080×1350 page size.

## License
MIT. See [LICENSE](LICENSE).
