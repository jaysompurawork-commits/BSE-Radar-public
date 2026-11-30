#!/usr/bin/env node
/**
 * Remotion Cloud Test — QA gate.
 *
 * Validates the rendered MP4 and produces:
 *   - contact sheet (representative frames from every scene)
 *   - scene-by-scene visual report
 *   - stream-duration report (ffprobe)
 *   - JSON QA report
 *
 * Fails on:
 *   - video/audio stream duration difference > 0.25s
 *   - extended unintended black/blank segments
 *   - missing essential scenes/assets
 *   - undecodable video stream
 *   - missing audio stream
 *
 * Short fades/transitions and intentional dark cinematic frames are allowed.
 */

const { execSync, execFileSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const OUT_DIR = path.resolve(ROOT, "out");
const MP4 = path.join(OUT_DIR, "test.mp4");
const CONTACT_SHEET = path.join(OUT_DIR, "contact-sheet.png");
const SCENE_REPORT = path.join(OUT_DIR, "scene-report.txt");
const QA_REPORT = path.join(OUT_DIR, "qa-report.json");

const MAX_DURATION_DIFF = 0.25;
const MAX_BLACK_SEGMENT_SECONDS = 1.0;
const MAX_BLACK_TOTAL_FRACTION = 0.10;
const NEAR_BLACK_BRIGHTNESS = 15.0;
const CONTACT_FRAMES = 12;

const MANIFEST = JSON.parse(
  fs.readFileSync(path.join(ROOT, "manifest.json"), "utf8"),
);

function run(cmd, opts = {}) {
  try {
    const out = execSync(cmd, { encoding: "utf8", stdio: ["pipe", "pipe", "pipe"], ...opts });
    return { code: 0, stdout: out, stderr: "" };
  } catch (e) {
    return {
      code: e.status,
      stdout: e.stdout ? e.stdout.toString() : "",
      stderr: e.stderr ? e.stderr.toString() : "",
    };
  }
}

function probe(args) {
  const res = run(`ffprobe -v error ${args.join(" ")}`);
  return res.stdout.trim();
}

function meanBrightness(png) {
  const res = run(
    `ffmpeg -v error -i "${png}" -vf signalstats=stat=tout+vrep+brng -f null -`,
  );
  const m = res.stderr.match(/mean:\s*([\d.]+)/);
  return m ? parseFloat(m[1]) : 0;
}

function main() {
  const issues = [];
  const critical = [];
  const details = {};

  if (!fs.existsSync(MP4)) {
    critical.push("rendered MP4 not found");
    writeReport({ passed: false, score: 0, issues, critical, details });
    process.exit(1);
  }

  // ---- Stream / container info ----
  const vcodec = probe(["-select_streams", "v:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", MP4]);
  const acodec = probe(["-select_streams", "a:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", MP4]);
  const containerDur = parseFloat(probe(["-show_entries", "format=duration", "-of", "csv=p=0", MP4]) || "0");
  const videoDur = parseFloat(probe(["-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", MP4]) || "0");
  const audioDur = parseFloat(probe(["-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", MP4]) || "0");

  details.video_stream_duration_sec = videoDur;
  details.audio_stream_duration_sec = audioDur;
  details.container_duration_sec = containerDur;
  details.video_codec = vcodec;
  details.audio_codec = acodec;

  if (!vcodec) critical.push("no video stream");
  if (!acodec) critical.push("no audio stream");
  if (containerDur <= 0) critical.push("zero container duration");
  if (videoDur <= 0) critical.push("zero video stream duration");

  // Duration difference check (<= 0.25s)
  let durDiff = null;
  if (videoDur > 0 && audioDur > 0) {
    durDiff = Math.abs(videoDur - audioDur);
    details.duration_diff_sec = Math.round(durDiff * 1000) / 1000;
    if (durDiff > MAX_DURATION_DIFF) {
      critical.push(
        `video duration (${videoDur.toFixed(2)}s) differs from audio duration (${audioDur.toFixed(2)}s) by ${durDiff.toFixed(2)}s (max ${MAX_DURATION_DIFF}s)`,
      );
    }
  }

  // ---- Decode all frames ----
  const decode = run(`ffmpeg -v error -i "${MP4}" -f null -`);
  if (decode.code !== 0 || /corrupt|invalid|error/i.test(decode.stderr)) {
    critical.push("video stream has decode errors / corrupt frames");
  }

  // ---- Extended black segments ----
  const black = run(
    `ffmpeg -v error -i "${MP4}" -vf blackdetect=d=${MAX_BLACK_SEGMENT_SECONDS}:pix_th=0.10 -an -f null -`,
  );
  const blackLines = (black.stderr.match(/black_detect/g) || []).length;
  let blackTotal = 0;
  for (const line of black.stderr.split("\n")) {
    const m = line.match(/duration:([\d.]+)/);
    if (m) blackTotal += parseFloat(m[1]);
  }
  if (blackLines > 0) {
    issues.push(`${blackLines} extended black segment(s) > ${MAX_BLACK_SEGMENT_SECONDS}s`);
    critical.push("extended unintended black segment detected");
  }
  if (containerDur > 0 && blackTotal / containerDur > MAX_BLACK_TOTAL_FRACTION) {
    issues.push(`>${Math.round(MAX_BLACK_TOTAL_FRACTION * 100)}% of video is black`);
  }
  details.black_segments = blackLines;
  details.black_total_seconds = Math.round(blackTotal * 100) / 100;

  // ---- Sample frames per scene + contact sheet ----
  const tmpDir = path.join(OUT_DIR, "qa-frames");
  fs.mkdirSync(tmpDir, { recursive: true });

  // Per-scene frames (at least one from every scene)
  const sceneFrames = [];
  for (const [i, scene] of MANIFEST.scenes.entries()) {
    const start = scene.start_seconds;
    let end = Math.min(scene.end_seconds, containerDur || MANIFEST.total_duration_seconds);
    if (end <= start) continue;
    const t = start + (end - start) * 0.5;
    const fp = path.join(tmpDir, `scene_${String(i).padStart(2, "0")}.png`);
    const res = run(`ffmpeg -y -ss ${t} -i "${MP4}" -frames:v 1 -q:v 2 "${fp}"`);
    if (res.code === 0 && fs.existsSync(fp) && fs.statSync(fp).size > 0) {
      sceneFrames.push({
        scene_index: i,
        scene_id: scene.scene_id,
        timestamp: Math.round(t * 100) / 100,
        mean_brightness: meanBrightness(fp),
      });
    }
  }

  // Contact sheet frames across full duration
  const contactFrames = [];
  for (let i = 0; i < CONTACT_FRAMES; i++) {
    const t = ((containerDur || MANIFEST.total_duration_seconds) * (i + 0.5)) / CONTACT_FRAMES;
    const fp = path.join(tmpDir, `contact_frame_${String(i).padStart(2, "0")}.png`);
    const res = run(`ffmpeg -y -ss ${t} -i "${MP4}" -frames:v 1 -q:v 2 "${fp}"`);
    if (res.code === 0 && fs.existsSync(fp) && fs.statSync(fp).size > 0) {
      contactFrames.push({ timestamp: Math.round(t * 100) / 100, path: fp, mean_brightness: meanBrightness(fp) });
    }
  }

  // Build contact sheet montage
  if (contactFrames.length > 0) {
    const inputs = contactFrames.flatMap((f) => ["-i", f.path]);
    const filter = contactFrames
      .map((_, i) => `[${i}:v]`)
      .join("") + `hstack=inputs=${contactFrames.length}`;
    const cs = run(`ffmpeg -y ${inputs.join(" ")} -filter_complex "${filter}" "${CONTACT_SHEET}"`);
    if (cs.code !== 0 || !fs.existsSync(CONTACT_SHEET)) {
      issues.push("contact sheet generation failed");
    } else {
      details.contact_sheet = CONTACT_SHEET;
    }
  }

  // Near-black frame check (only fail if >half sampled frames near-black)
  const nearBlack = contactFrames.filter((f) => f.mean_brightness < NEAR_BLACK_BRIGHTNESS);
  if (contactFrames.length && nearBlack.length > contactFrames.length * 0.5) {
    critical.push(`${nearBlack.length}/${contactFrames.length} sampled frames near-black`);
  }

  // Visual change between consecutive frames (PSNR signal, not sole proof)
  const diffs = [];
  for (let i = 1; i < contactFrames.length; i++) {
    const res = run(
      `ffmpeg -v error -i "${contactFrames[i - 1].path}" -i "${contactFrames[i].path}" -filter_complex "[0:v][1:v]psnr" -f null -`,
    );
    const m = res.stderr.match(/PSNR y:([\d.]+)/);
    const psnr = m ? parseFloat(m[1]) : 0;
    diffs.push(psnr > 0 ? 100 - psnr : 0);
  }
  if (diffs.length) {
    const changed = diffs.filter((d) => d > 5).length;
    details.visual_change_fraction = Math.round((changed / diffs.length) * 100) / 100;
    if (changed / diffs.length < 0.20) {
      critical.push("insufficient visual change across frames");
    }
  }

  // Scene coverage: every scene should have a sampled frame
  const sceneCoverage = sceneFrames.length;
  const totalScenes = MANIFEST.scenes.length;
  details.scene_count = totalScenes;
  details.scenes_with_frames = sceneCoverage;
  if (totalScenes > 0 && sceneCoverage < totalScenes) {
    issues.push(`only ${sceneCoverage}/${totalScenes} scenes have sampled frames`);
  }

  // ---- Missing essential scenes/assets ----
  const missingEssential = MANIFEST.scenes.filter(
    (s) => (s.essential !== false) && !sceneFrames.some((f) => f.scene_id === s.scene_id),
  );
  if (missingEssential.length) {
    critical.push(`${missingEssential.length} essential scene(s) missing from render`);
  }

  // ---- Audio not silent ----
  const vol = run(`ffmpeg -v error -i "${MP4}" -af volumedetect -f null -`);
  const meanVolM = vol.stderr.match(/mean volume:\s*([-\d.]+)/);
  const maxVolM = vol.stderr.match(/max volume:\s*([-\d.]+)/);
  const meanVol = meanVolM ? parseFloat(meanVolM[1]) : null;
  const maxVol = maxVolM ? parseFloat(maxVolM[1]) : null;
  if (meanVol !== null && meanVol < -40) issues.push(`narration too quiet (mean ${meanVol} dB)`);
  if (maxVol !== null && maxVol < -30) issues.push(`audio nearly silent (max ${maxVol} dB)`);

  // ---- Scoring ----
  let score = 100;
  score -= critical.length * 25;
  score -= issues.length * 5;
  score = Math.max(0, Math.min(100, score));

  const passed = critical.length === 0 && score >= 80;

  const report = {
    passed,
    score,
    issues,
    critical_errors: critical,
    contact_sheet: details.contact_sheet || null,
    details: {
      ...details,
      sampled_frames: contactFrames.length,
      near_black_frames: nearBlack.length,
      scene_frames: sceneFrames,
      duration_diff_sec: durDiff ? Math.round(durDiff * 1000) / 1000 : null,
    },
  };

  writeReport(report);

  // Write scene report
  let sr = `Remotion Cloud Test — Scene Report\n`;
  sr += `================================\n`;
  sr += `Duration: ${containerDur.toFixed(2)}s | Video: ${videoDur.toFixed(2)}s | Audio: ${audioDur.toFixed(2)}s | Diff: ${durDiff ? durDiff.toFixed(3) : "n/a"}s\n`;
  sr += `Scenes: ${totalScenes} | Scenes with frames: ${sceneCoverage}\n`;
  sr += `Critical: ${critical.length} | Issues: ${issues.length} | Score: ${score}\n\n`;
  sr += `Per-scene frames:\n`;
  for (const f of sceneFrames) {
    sr += `  [${f.scene_index}] ${f.scene_id} @ ${f.timestamp}s brightness=${f.mean_brightness.toFixed(1)}\n`;
  }
  fs.writeFileSync(SCENE_REPORT, sr);

  console.log(`QA: passed=${passed} score=${score} critical=${critical.length} issues=${issues.length}`);
  if (!passed) {
    console.log("CRITICAL:", critical);
    console.log("ISSUES:", issues);
    process.exit(1);
  }
}

function writeReport(report) {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  fs.writeFileSync(QA_REPORT, JSON.stringify(report, null, 2));
}

main();
