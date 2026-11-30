#!/usr/bin/env node
/**
 * Remotion Cloud Test — TTS tool.
 *
 * Generates narration audio (MP3) using edge-tts (Microsoft Edge neural TTS).
 * Falls back to a silent tone if the network is unavailable so the render
 * pipeline can still complete in a locked-down runner.
 */

const { execSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const AUDIO_DIR = path.resolve(__dirname, "../audio");
const OUT = path.join(AUDIO_DIR, "narration.mp3");
const NARRATION =
  "Welcome to this quick lesson on how a simple process works. " +
  "First, we take an input. Next, we transform it through a series of steps. " +
  "Finally, we deliver the output. Animated diagrams and infographics make " +
  "each stage easy to follow. Thanks for watching.";

async function main() {
  fs.mkdirSync(AUDIO_DIR, { recursive: true });

  // Try edge-tts first (needs network).
  try {
    execSync(
      `npx --yes edge-tts --voice "en-US-GuyNeural" --text "${NARRATION.replace(
        /"/g,
        '\\"',
      )}" --write-media "${OUT}"`,
      { stdio: "pipe", timeout: 120000 },
    );
    if (fs.existsSync(OUT) && fs.statSync(OUT).size > 1000) {
      console.log(`TTS: wrote ${OUT} (${fs.statSync(OUT).size} bytes)`);
      return;
    }
  } catch (err) {
    console.warn("TTS: edge-tts failed, falling back to silent tone:", err.message);
  }

  // Fallback: generate ~12s of silent (very low-volume tone) audio so the
  // render still has an audio stream. This keeps the pipeline runnable offline.
  execSync(
    `ffmpeg -y -f lavfi -i anullsrc=r=44100:cl=mono -t 12 -q:a 9 -acodec libmp3lame "${OUT}"`,
    { stdio: "pipe", timeout: 60000 },
  );
  console.log(`TTS: wrote fallback silent audio ${OUT}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
