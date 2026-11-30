/**
 * Remotion Cloud Test — scene components.
 *
 * Self-contained, dependency-free vector compositions (no external images,
 * fonts or media) so the cloud runner renders deterministically.
 *
 * Scenes:
 *  1. establishing_shot   — animated background + title typography
 *  2. character_intro     — animated rigged character + narration caption
 *  3. animated_diagram    — animated educational diagram (required)
 *  4. infographic         — animated bars
 *  5. closing             — character + closing typography
 *
 * Never a gradient-only placeholder.
 */

import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;

/** Ease an animated value from 0 to 1 over a frame range. */
const ease = (frame: number, start: number, end: number) =>
  interpolate(frame, [start, end], [0, 1]);

/** Linear interpolation helper. */
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

// ---------------------------------------------------------------------------
// Background: slowly shifting animated gradient (never static)
// ---------------------------------------------------------------------------

interface AnimatedBackgroundProps {
  color1: string;
  color2: string;
  color3: string;
}

export const AnimatedBackground: React.FC<AnimatedBackgroundProps> = ({
  color1,
  color2,
  color3,
}) => {
  const frame = useCurrentFrame();
  const shift = interpolate(frame, [0, 150], [0, 1]);
  return (
    <AbsoluteFill>
      <rect x={0} y={0} width={WIDTH} height={HEIGHT} fill={color2} />
      <circle
        cx={WIDTH * 0.3}
        cy={HEIGHT * 0.3 + Math.sin(shift * 0.5) * 20}
        r={200 + Math.sin(shift) * 40}
        fill={color1}
        opacity={0.6}
      />
      <circle
        cx={WIDTH * 0.7}
        cy={HEIGHT * 0.7 - Math.sin(shift * 0.5) * 20}
        r={160 + Math.cos(shift) * 30}
        fill={color3}
        opacity={0.4}
      />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// Animated rigged 2D character (head, eyes, mouth, body, breathing)
// ---------------------------------------------------------------------------

interface CharacterProps {
  x: number;
  y: number;
  scale?: number;
  mood?: "neutral" | "happy" | "surprised" | "serious" | "thinking";
}

export const AnimatedCharacter: React.FC<CharacterProps> = ({
  x,
  y,
  scale = 1,
  mood = "neutral",
}) => {
  const frame = useCurrentFrame();
  const breathe = Math.sin((frame / 30) * 2 * Math.PI) * 0.02 + 1;
  const blink = frame % 90 === 0 ? 1 : 0;

  const mouthShape =
    mood === "happy"
      ? "smile"
      : mood === "surprised"
        ? "open"
        : mood === "serious"
          ? "straight"
          : "thinking";

  return (
    <AbsoluteFill
      style={{
        transform: `translate(${x}px, ${y}px) scale(${scale * breathe})`,
      }}
    >
      <ellipse cx={0} cy={110} rx={40 * scale} ry={14 * scale} fill="rgba(0,0,0,0.15)" />
      <path
        d="M -20,-40 Q 0,-60 20,-40 L 25,40 Q 0,55 -25,40 Z"
        fill="#2a4a5f"
        stroke="#1d3548"
        strokeWidth={2}
      />
      <circle cx={0} cy={-30} r={28 * scale} fill="#f0d9b5" stroke="#c08a5d" strokeWidth={2} />
      <path d="M -8,-10 Q 0,0 8,-10" stroke="#f0d9b5" strokeWidth={10} fill="none" />
      <path
        d="M -28,-30 Q 0,-50 28,-30 Q 30,-10 0,-5 Q -30,-10 -28,-30 Z"
        fill="#4a3728"
      />
      <circle cx={-10} cy={-32} r={EYE_RADIUS} fill="white" />
      <circle cx={-10} cy={-32} r={blink ? 2 : 7} fill="#3b2a20" />
      <circle cx={10} cy={-32} r={EYE_RADIUS} fill="white" />
      <circle cx={10} cy={-32} r={blink ? 2 : 7} fill="#3b2a20" />
      <path d="M -16,-44 Q -10,-50 -4,-44" stroke="#3b2a20" strokeWidth={3} fill="none" />
      <path d="M 4,-44 Q 10,-50 16,-44" stroke="#3b2a20" strokeWidth={3} fill="none" />
      {mouthShape === "smile" && (
        <path
          d="M -8,-22 Q 0,-16 8,-22"
          stroke="#c08a5d"
          strokeWidth={3}
          fill="none"
          strokeLinecap="round"
        />
      )}
      {mouthShape === "open" && (
        <ellipse cx={0} cy={-22} rx={6} ry={10} fill="#c08a5d" />
      )}
      {mouthShape === "straight" && (
        <path
          d="M -8,-22 Q 0,-22 8,-22"
          stroke="#c08a5d"
          strokeWidth={3}
          fill="none"
          strokeLinecap="round"
        />
      )}
      {mouthShape === "thinking" && (
        <path
          d="M -6,-24 Q 0,-20 6,-24"
          stroke="#c08a5d"
          strokeWidth={3}
          fill="none"
          strokeLinecap="round"
        />
      )}
      <path
        d="M -22,-25 Q -40,-10 -35,15"
        stroke="#f0d9b5"
        strokeWidth={10}
        strokeLinecap="round"
        fill="none"
      />
      <path
        d="M 22,-25 Q 40,-10 35,15"
        stroke="#f0d9b5"
        strokeWidth={10}
        strokeLinecap="round"
        fill="none"
      />
    </AbsoluteFill>
  );
};

const EYE_RADIUS = 14;

// ---------------------------------------------------------------------------
// Animated educational diagram — nodes, connecting arrows, labels animate in
// ---------------------------------------------------------------------------

interface AnimatedDiagramProps {
  nodes: Array<{ id: string; label: string; x: number; y: number; color: string }>;
  edges: Array<{ from: string; to: string; label?: string }>;
}

export const AnimatedDiagram: React.FC<AnimatedDiagramProps> = ({
  nodes,
  edges,
}) => {
  const frame = useCurrentFrame();
  const total = 300;

  return (
    <AbsoluteFill>
      {edges.map((edge, i) => {
        const fromNode = nodes.find((n) => n.id === edge.from);
        const toNode = nodes.find((n) => n.id === edge.to);
        if (!fromNode || !toNode) return null;
        const delay = i * 40;
        const progress = ease(frame, delay, delay + 60);
        const sx = lerp(fromNode.x, toNode.x, progress);
        const sy = lerp(fromNode.y, toNode.y, progress);
        return (
          <g key={`edge-${i}`}>
            <line
              x1={fromNode.x}
              y1={fromNode.y}
              x2={sx}
              y2={sy}
              stroke="#3b82f6"
              strokeWidth={3}
              opacity={progress}
            />
            {progress > 0.8 && (
              <polyline
                points={`${sx},${sy} ${sx - 6},${sy - 6} ${sx},${sy} ${sx - 6},${sy + 6}`}
                fill="#3b82f6"
              />
            )}
            {edge.label && progress > 0.6 && (
              <text
                x={(fromNode.x + toNode.x) / 2}
                y={(fromNode.y + toNode.y) / 2 - 10}
                fontSize={14}
                fill="#1e293b"
                fontWeight="bold"
                textAnchor="middle"
              >
                {edge.label}
              </text>
            )}
          </g>
        );
      })}
      {nodes.map((node) => {
        const delay = 120;
        const nodeProgress = ease(frame, delay, delay + 40);
        const scale = interpolate(nodeProgress, [0, 1], [0, 1]);
        const opacity = interpolate(nodeProgress, [0, 1], [0, 1]);
        return (
          <g
            key={node.id}
            style={{
              transform: `translate(${node.x}px, ${node.y}px) scale(${scale})`,
              opacity,
            }}
          >
            <rect x={-30} y={-20} width={60} height={40} rx={8} fill={node.color} stroke="#1e293b" strokeWidth={2} />
            <text x={0} y={7} fontSize={13} fill="white" textAnchor="middle" fontWeight="bold">
              {node.label}
            </text>
          </g>
        );
      })}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// Animated infographic — bars grow in sequence
// ---------------------------------------------------------------------------

interface InfographicProps {
  title: string;
  bars: Array<{ label: string; value: number; color: string }>;
}

export const Infographic: React.FC<InfographicProps> = ({ title, bars }) => {
  const frame = useCurrentFrame();
  const maxBarWidth = 500;
  const startY = 300;

  return (
    <AbsoluteFill>
      <text x={WIDTH / 2} y={100} fontSize={34} fill="#1e293b" textAnchor="middle" fontWeight="bold">
        {title}
      </text>
      {bars.map((bar, i) => {
        const delay = i * 50;
        const progress = ease(frame, delay, delay + 60);
        const barWidth = interpolate(progress, [0, 1], [0, bar.value * maxBarWidth]);
        const y = startY + i * 110;
        return (
          <g key={bar.label}>
            <text x={40} y={y + 30} fontSize={18} fill="#1e293b">
              {bar.label}
            </text>
            <rect x={40} y={y} width={barWidth} height={50} fill={bar.color} rx={6} />
            <text
              x={40 + barWidth + 10}
              y={y + 34}
              fontSize={16}
              fill="#1e293b"
              fontWeight="bold"
            >
              {bar.value}
            </text>
          </g>
        );
      })}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// Cinematic typography — animated text with kinetic entry
// ---------------------------------------------------------------------------

interface TypographyProps {
  lines: Array<{
    text: string;
    start: number;
    end: number;
    x: number;
    y: number;
    size: number;
    color: string;
  }>;
}

export const CinematicTypography: React.FC<TypographyProps> = ({ lines }) => {
  const frame = useCurrentFrame();

  return (
    <AbsoluteFill>
      {lines.map((line, i) => {
        const visible = frame >= line.start && frame <= line.end;
        if (!visible) return null;
        const progress = ease(frame, line.start, line.end);
        const opacity = interpolate(progress, [0, 0.3, 1], [0, 0.3, 1]);
        const scale = interpolate(progress, [0, 1], [0.8, 1]);
        const yOffset = interpolate(progress, [0, 1], [30, 0]);
        return (
          <text
            key={i}
            x={line.x}
            y={line.y + yOffset}
            fontSize={line.size}
            fill={line.color}
            textAnchor="middle"
            fontWeight="bold"
            fontFamily="Arial, sans-serif"
            style={{ opacity }}
          >
            {line.text}
          </text>
        );
      })}
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// Scene composer — dispatches to the right component per scene purpose
// ---------------------------------------------------------------------------

interface SceneCompositionProps {
  scene: any;
  categoryColors: string[];
}

export const SceneComposition: React.FC<SceneCompositionProps> = ({
  scene,
  categoryColors,
}) => {
  const [c1, c2, c3] = categoryColors;
  const fps = 30;
  const durationFrames = (scene.duration_seconds || 8) * fps;

  switch (scene.purpose) {
    case "character_intro":
    case "character_dialogue":
      return (
        <>
          <AnimatedBackground color1={c1} color2={c2} color3={c3} />
          <AnimatedCharacter x={WIDTH / 2} y={HEIGHT * 0.55} scale={1.2} mood="happy" />
          <CinematicTypography
            lines={[
              {
                text: scene.narration_segment,
                start: 0,
                end: durationFrames,
                x: WIDTH / 2,
                y: HEIGHT * 0.85,
                size: 28,
                color: "#ffffff",
              },
            ]}
          />
        </>
      );
    case "animated_diagram":
      return (
        <>
          <AnimatedBackground color1={c1} color2={c2} color3={c3} />
          <CinematicTypography
            lines={[
              {
                text: scene.visual_description || "How it works",
                start: 0,
                end: 30,
                x: WIDTH / 2,
                y: HEIGHT * 0.18,
                size: 30,
                color: "#1e293b",
              },
            ]}
          />
          <AnimatedDiagram
            nodes={[
              { id: "a", label: "Input", x: WIDTH / 4, y: HEIGHT / 3, color: "#3b82f6" },
              { id: "b", label: "Process", x: WIDTH / 2, y: HEIGHT / 2, color: "#10b981" },
              { id: "c", label: "Output", x: (3 * WIDTH) / 4, y: HEIGHT / 3, color: "#f59e0b" },
            ]}
            edges={[
              { from: "a", to: "b", label: "transform" },
              { from: "b", to: "c", label: "deliver" },
            ]}
          />
        </>
      );
    case "infographic":
      return (
        <>
          <AnimatedBackground color1={c1} color2={c2} color3={c3} />
          <Infographic
            title={scene.visual_description}
            bars={[
              { label: "Key insight 1", value: 75, color: "#3b82f6" },
              { label: "Key insight 2", value: 60, color: "#10b981" },
              { label: "Key insight 3", value: 85, color: "#f59e0b" },
            ]}
          />
        </>
      );
    case "establishing_shot":
    case "closing":
    case "transition":
    default:
      return (
        <>
          <AnimatedBackground color1={c1} color2={c2} color3={c3} />
          <AnimatedCharacter x={WIDTH / 2} y={HEIGHT * 0.6} scale={1.0} mood="neutral" />
          <CinematicTypography
            lines={[
              {
                text: scene.visual_description || scene.narration_segment,
                start: 0,
                end: durationFrames,
                x: WIDTH / 2,
                y: HEIGHT * 0.5,
                size: 32,
                color: "#ffffff",
              },
            ]}
          />
        </>
      );
  }
};

// ---------------------------------------------------------------------------
// Main Remotion composition
// ---------------------------------------------------------------------------

interface CompositionProps {
  manifest: any;
}

export const ShortsComposition: React.FC<CompositionProps> = ({ manifest }) => {
  const { fps, width, height, scenes, audio_path } = manifest;
  const frame = useCurrentFrame();
  const config = useVideoConfig();

  const activeScene = scenes.find((s: any) => {
    const startFrame = (s.start_seconds || 0) * (config?.fps || fps);
    const endFrame = (s.end_seconds || 0) * (config?.fps || fps);
    return frame >= startFrame && frame < endFrame;
  });

  const categoryColors = ["#2d1b3d", "#5b2a6b", "#c39bd3"];

  return (
    <>
      {audio_path ? (
        <Audio src={audio_path} />
      ) : null}
      {activeScene ? (
        <SceneComposition scene={activeScene} categoryColors={categoryColors} />
      ) : (
        <AbsoluteFill>
          <AnimatedBackground color1="#1a1a2e" color2="#0f3460" color3="#e94560" />
        </AbsoluteFill>
      )}
    </>
  );
};
