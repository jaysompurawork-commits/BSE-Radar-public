#!/usr/bin/env node
/**
 * Remotion Cloud Test — manifest generator.
 *
 * Builds a RemotionManifest JSON describing a 12-second test video with five
 * visibly different scenes including an animated educational diagram, plus
 * synchronized captions and narration segments.
 */

const fs = require("fs");
const path = require("path");

const FPS = 30;
const WIDTH = 1080;
const HEIGHT = 1920;

// Scene: [start, end, narration, visual_description, purpose, camera]
const SCENES = [
  {
    scene_id: "scene-1",
    start_seconds: 0,
    end_seconds: 2.5,
    duration_seconds: 2.5,
    narration_segment: "Welcome to this quick lesson on how a simple process works.",
    visual_description: "Welcome to the process lesson",
    purpose: "establishing_shot",
    camera: "Slow zoom in",
  },
  {
    scene_id: "scene-2",
    start_seconds: 2.5,
    end_seconds: 5,
    duration_seconds: 2.5,
    narration_segment: "First, we take an input.",
    visual_description: "Character introduces the input stage",
    purpose: "character_intro",
    camera: "Static hold",
  },
  {
    scene_id: "scene-3",
    start_seconds: 5,
    end_seconds: 8,
    duration_seconds: 3,
    narration_segment: "Next, we transform it through a series of steps.",
    visual_description: "Animated educational diagram showing input, process, output",
    purpose: "animated_diagram",
    camera: "Pan across diagram",
  },
  {
    scene_id: "scene-4",
    start_seconds: 8,
    end_seconds: 10.5,
    duration_seconds: 2.5,
    narration_segment: "Animated diagrams and infographics make each stage easy to follow.",
    visual_description: "Animated bar infographic with three key insights",
    purpose: "infographic",
    camera: "Static hold",
  },
  {
    scene_id: "scene-5",
    start_seconds: 10.5,
    end_seconds: 12,
    duration_seconds: 1.5,
    narration_segment: "Thanks for watching.",
    visual_description: "Closing screen with character and thanks",
    purpose: "closing",
    camera: "Slow zoom out",
  },
];

const TOTAL = 12;

const manifest = {
  production_id: "remotion-cloud-test",
  category: "educational",
  subject: "process demonstration",
  language: "en",
  total_duration_seconds: TOTAL,
  fps: FPS,
  width: WIDTH,
  height: HEIGHT,
  audio_path: path.resolve(__dirname, "../audio/narration.mp3").replace(/\\/g, "/"),
  scenes: SCENES,
  captions: [
    { text: "Welcome to this quick lesson on how a simple process works.", start: 0, end: 2.5 },
    { text: "First, we take an input.", start: 2.5, end: 5 },
    { text: "Next, we transform it through a series of steps.", start: 5, end: 8 },
    { text: "Animated diagrams and infographics make each stage easy to follow.", start: 8, end: 10.5 },
    { text: "Thanks for watching.", start: 10.5, end: 12 },
  ],
  synthetic_media_disclosure: true,
};

const OUT = path.resolve(__dirname, "../manifest.json");
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(manifest, null, 2));
console.log(`Manifest written to ${OUT} (${TOTAL}s, ${SCENES.length} scenes)`);
