# Daily Unknown — YouTube Shorts Generator

A GitHub Actions project that automatically creates one vertical, narrated MP4 Short per day from a curated fact bank.

## What it does

- Picks a topic from `scripts/topics.json` using the current date.
- Generates English narration with Edge TTS (`en-US-GuyNeural`).
- Creates a dark, atmospheric background locally with Pillow.
- Renders a 1080 × 1920 MP4 with slow camera movement and timed captions using FFmpeg.
- Saves the MP4 and a text file containing the suggested title, description, hashtags, narration, and source link.
- Runs daily at 08:00 Philippine time, or on demand.

## Important limitations

- **No paid AI API is required.** Scripts are selected from the included fact bank; this starter version does not ask a generative AI to invent new facts.
- Edge TTS is a free online service interface, not a guaranteed or unlimited commercial API. It requires internet access and may change or become unavailable.
- GitHub Actions creates a downloadable artifact. It does **not** publish directly to YouTube. Direct publishing requires YouTube Data API setup, OAuth credentials, and careful account permissions.
- The generated backgrounds are designed graphics, not real documentary footage. You can replace them with licensed footage in a future version.
- Review factual claims, narration, and source links before publishing. The source link is a starting point for verification, not a guarantee that every sentence is fully supported.

## Set up on GitHub

1. Sign in at https://github.com and create a new repository named `daily-unknown-video-generator`.
2. Choose **Add file → Upload files** and upload the contents of this project ZIP. Keep the `.github/workflows/generate.yml` path intact.
3. Commit the files to the repository's default branch.
4. Open the repository's **Actions** tab. If prompted, enable GitHub Actions.
5. Select **Generate Daily Unknown Short** in the left sidebar.
6. Click **Run workflow → Run workflow** to make your first video.
7. Wait for the run to finish. Open the completed run and download the artifact named `daily-unknown-short-...`.
8. Extract the ZIP. Your MP4 and `*-upload.txt` notes will be inside `output/`.

The scheduled run is set to 00:00 UTC, which is 08:00 in the Philippines. GitHub may delay scheduled jobs during busy periods. Scheduled workflows run from the default branch.

## Customize the channel

### Change topics
Edit `scripts/topics.json`. Each entry needs:
- `id`: unique short identifier
- `title`: short on-screen headline
- `narration`: factual voiceover, ideally 35–55 words for a short
- `description`: one-sentence summary
- `source`: a trustworthy reference URL

Add more topics to keep the daily rotation fresh. The date-based picker cycles through the list.

### Change voice
Edit the `TTS_VOICE` value in the workflow. Examples include:
- `en-US-GuyNeural`
- `en-US-JennyNeural`
- `en-GB-RyanNeural`

Voice availability is controlled by the Edge TTS service.

### Change schedule
Edit the cron expression in `.github/workflows/generate.yml`. GitHub cron uses UTC.

## Run locally (optional)

Requires Python 3.11+, FFmpeg, and internet access for Edge TTS.

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Copyright and publishing checklist

- Check the factual claims against the linked source.
- Check pronunciation and captions.
- Use only music, footage, and images you own or are licensed to use. This starter project does not add background music.
- Review YouTube's current monetization and reused/repetitious content policies. Automation alone does not make content eligible for monetization.
- Upload manually through YouTube Studio in this starter version.

## Project structure

```text
daily-unknown-video-generator/
├── .github/workflows/generate.yml
├── scripts/topics.json
├── output/.gitkeep
├── main.py
├── requirements.txt
├── .gitignore
└── README.md
```
