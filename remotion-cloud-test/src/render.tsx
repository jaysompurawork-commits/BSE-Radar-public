/**
 * Remotion Cloud Test — render entry point.
 *
 * Usage:
   npx ts-node src/render.ts <output.mp4> <manifest.json>
 *
 * Reads a RemotionManifest JSON file and renders the full test MP4 with
 * embedded narration audio.
 */

import React from "react";
import path from "node:path";
import { Composition } from "remotion";
import { renderMedia, renderStill } from "@remotion/renderer";
import { ShortsComposition } from "./scenes/ShortsComposition";
import type { RemotionManifest } from "./remotion_types";

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;

/**
 * Render the full test MP4 from a Remotion manifest.
 * Returns the output path and duration info.
 */
export async function renderShort(
  manifest: RemotionManifest,
  outputPath: string,
): Promise<{ outputPath: string; durationSeconds: number; frameCount: number }> {
  const durationInFrames = Math.round(
    manifest.total_duration_seconds * manifest.fps,
  );

  const props = {
    manifest,
  };

  await renderMedia({
    composition: (
      <Composition
        id="ShortsComposition"
        component={ShortsComposition as any}
        durationInFrames={durationInFrames}
        fps={manifest.fps}
        width={manifest.width}
        height={manifest.height}
      />
    ) as any,
    serveUrl: `file://${process.cwd().replace(/\\/g, "/")}/src/index.html`,
    codec: "h264",
    outputLocation: outputPath,
    inputProps: props,
    concurrency: 1,
  });

  const frameCount = durationInFrames;
  return {
    outputPath,
    durationSeconds: manifest.total_duration_seconds,
    frameCount,
  };
}

/**
 * Render a single frame (for contact sheet / QA inspection).
 */
export async function renderFrame(
  manifest: RemotionManifest,
  timeInSeconds: number,
  outputPath: string,
): Promise<string> {
  const frame = Math.round(timeInSeconds * manifest.fps);
  await renderStill({
    composition: (
      <Composition
        id="ShortsComposition"
        component={ShortsComposition as any}
        durationInFrames={1}
        fps={manifest.fps}
        width={manifest.width}
        height={manifest.height}
      />
    ) as any,
    serveUrl: `file://${process.cwd().replace(/\\/g, "/")}/src/index.html`,
    frame,
    inputProps: { manifest },
    output: outputPath,
  });
  return outputPath;
}

if (require.main === module) {
  const args = process.argv.slice(2);
  const outputPath = args[0];
  const propsFile = args[1];

  if (!outputPath || !propsFile) {
    console.error(
      "Usage: ts-node src/render.ts <output.mp4> <manifest.json>",
    );
    process.exit(1);
  }

  const manifest = require(path.resolve(process.cwd(), propsFile)) as RemotionManifest;
  renderShort(manifest, outputPath).then((result) => {
    console.log(
      `Rendered ${result.outputPath} (${result.durationSeconds}s, ${result.frameCount} frames)`,
    );
  });
}
