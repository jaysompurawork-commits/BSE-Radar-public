/**
 * Remotion Cloud Test — types.
 *
 * Minimal manifest used by the test render. Mirrors the production
 * RemotionManifest shape but only what the test needs.
 */

export interface RemotionScene {
  scene_id: string;
  start_seconds: number;
  end_seconds: number;
  duration_seconds: number;
  narration_segment: string;
  visual_description: string;
  purpose: string;
  assets: any[];
  motion_description: string;
  transition: string;
  camera: string;
  essential: boolean;
}

export interface RemotionManifest {
  production_id: string;
  category: string;
  subject: string;
  language: string;
  total_duration_seconds: number;
  fps: number;
  width: number;
  height: number;
  audio_path: string;
  scenes: RemotionScene[];
  captions: Array<{ text: string; start: number; end: number }>;
  synthetic_media_disclosure: boolean;
}

export interface RenderResult {
  output_path: string;
  duration_seconds: number;
  width: number;
  height: number;
  fps: number;
  scene_count: number;
  frames: number;
}
