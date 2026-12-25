"""Interactive, touch-friendly 3D & 2D chessboard using Streamlit Components v2.

When 3D mode is enabled, renders a real Three.js WebGL chessboard with
sculpted 3D Staunton pieces, studio shadows, beveled marble/wood squares,
parabolic move animations, and touch/mouse raycasting (with automatic fallback
to the 2D SVG board if Three.js cannot be loaded).
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from pathlib import Path
from typing import Any

import chess
import streamlit as st

ASSETS_DIR = Path(__file__).parent / "assets"

BOARD_THEMES: dict[str, dict[str, Any]] = {
    "Studio wood": {
        "light": "#d8be98",
        "dark": "#6d482f",
        "grainLight": "#bfa074",
        "grainDark": "#4b2f1c",
        "lastLight": "#dfc97a",
        "lastDark": "#8f7438",
        "frame": "#5b3c27",
        "frameBorder": "#3b2517",
        "frameDepth": "#24160d",
        "dot": "rgba(255, 245, 230, 0.42)",
        "accent": "#c2783e",
        "boardFile": "wood3.jpg",
        "surfaceMode": "wood",
        "studioBg": "radial-gradient(circle at 22% 18%, #3c3c3f 0%, #1c1c1e 55%, #111113 100%)",
        "tableColor": "#1d1d1f",
        "whitePiece": "#d6b384",
        "blackPiece": "#352620",
        "pieceRoughness": 0.42,
        "pieceMetalness": 0.04,
        "uiAccent": "#7c4a27",
        "uiBgLight": "#f6f2ec",
        "uiCardLight": "#ece5db",
        "uiBgDark": "#161514",
        "uiCardDark": "#221f1c",
    },
    "Royal marble": {
        "light": "#e7efe0",
        "dark": "#8ca199",
        "lastLight": "#e5e88b",
        "lastDark": "#a9ba6f",
        "frame": "#183924",
        "frameBorder": "#0f2416",
        "frameDepth": "#0a1910",
        "dot": "rgba(24, 57, 36, 0.36)",
        "accent": "#22c55e",
        "boardFile": "",
        "whitePiece": "#e6d3ad",
        "blackPiece": "#453533",
        "pieceRoughness": 0.34,
        "pieceMetalness": 0.06,
        "uiAccent": "#183924",
        "uiBgLight": "#f3f7f2",
        "uiCardLight": "#e7efe6",
        "uiBgDark": "#111a14",
        "uiCardDark": "#19261d",
    },
    "Classic wood": {
        "light": "#f0d9b5",
        "dark": "#b58863",
        "lastLight": "#e6e17f",
        "lastDark": "#b9b34d",
        "frame": "#4a3222",
        "frameBorder": "#2e1f15",
        "frameDepth": "#26180f",
        "dot": "rgba(38, 26, 17, 0.34)",
        "accent": "#d97706",
        "boardFile": "wood3.jpg",
        "whitePiece": "#f3d8a3",
        "blackPiece": "#5a2f1c",
        "pieceRoughness": 0.36,
        "pieceMetalness": 0.05,
        "uiAccent": "#7c3f18",
        "uiBgLight": "#faf5ee",
        "uiCardLight": "#f1e8dc",
        "uiBgDark": "#1a1410",
        "uiCardDark": "#261d17",
    },
    "Emerald": {
        "light": "#eeeed2",
        "dark": "#769656",
        "lastLight": "#f6f669",
        "lastDark": "#baca2b",
        "frame": "#2f3e26",
        "frameBorder": "#1e2918",
        "frameDepth": "#161f12",
        "dot": "rgba(25, 42, 20, 0.34)",
        "accent": "#16a34a",
        "boardFile": "green-plastic.png",
        "whitePiece": "#f5f7ee",
        "blackPiece": "#242a26",
        "pieceRoughness": 0.26,
        "pieceMetalness": 0.08,
        "uiAccent": "#15803d",
        "uiBgLight": "#f2f8f2",
        "uiCardLight": "#e5efe5",
        "uiBgDark": "#111913",
        "uiCardDark": "#1a261d",
    },
    "Ocean slate": {
        "light": "#e2e8f0",
        "dark": "#6481a3",
        "lastLight": "#b8dbef",
        "lastDark": "#5da5cf",
        "frame": "#1e293b",
        "frameBorder": "#0f172a",
        "frameDepth": "#090f1d",
        "dot": "rgba(15, 23, 42, 0.34)",
        "accent": "#0284c7",
        "boardFile": "blue-marble.jpg",
        "whitePiece": "#dce7f5",
        "blackPiece": "#1e3352",
        "pieceRoughness": 0.22,
        "pieceMetalness": 0.22,
        "uiAccent": "#0369a1",
        "uiBgLight": "#f1f5f9",
        "uiCardLight": "#e2e8f0",
        "uiBgDark": "#0f172a",
        "uiCardDark": "#1e293b",
    },
}


def _file_to_data_uri(path: Path, mime: str) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _load_piece_uris() -> dict[str, str]:
    mapping = {
        "K": "wK.svg", "Q": "wQ.svg", "R": "wR.svg",
        "B": "wB.svg", "N": "wN.svg", "P": "wP.svg",
        "k": "bK.svg", "q": "bQ.svg", "r": "bR.svg",
        "b": "bB.svg", "n": "bN.svg", "p": "bP.svg",
    }
    return {
        symbol: _file_to_data_uri(ASSETS_DIR / "pieces" / fname, "image/svg+xml")
        for symbol, fname in mapping.items()
    }


def _load_board_uris() -> dict[str, str]:
    uris: dict[str, str] = {}
    for name, cfg in BOARD_THEMES.items():
        if not cfg["boardFile"]:
            continue
        fpath = ASSETS_DIR / "boards" / cfg["boardFile"]
        if fpath.exists():
            mime = "image/png" if fpath.suffix == ".png" else "image/jpeg"
            uris[name] = _file_to_data_uri(fpath, mime)
    return uris


PIECE_SVGS: dict[str, str] = _load_piece_uris()
BOARD_TEXTURES: dict[str, str] = _load_board_uris()

_HTML = """
<div id="chess-wrapper">
  <div id="webgl-shell" hidden>
    <canvas id="webgl-canvas" aria-label="3D interactive chessboard"></canvas>
  </div>
  <div id="board-frame">
    <div id="board-grid" role="grid" aria-label="Interactive chessboard"></div>
  </div>
  <div id="promo-overlay" hidden>
    <div id="promo-dialog" role="dialog" aria-label="Choose promotion piece">
      <div id="promo-title">Promote pawn</div>
      <div id="promo-choices"></div>
      <button id="promo-cancel" type="button">Cancel</button>
    </div>
  </div>
  <div id="drag-ghost" aria-hidden="true" hidden></div>
</div>
"""

_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: var(--st-font, system-ui, -apple-system, sans-serif);
}

#chess-wrapper {
  position: relative;
  width: 100%;
  max-width: 540px;
  margin: 0 auto;
  user-select: none;
  -webkit-user-select: none;
  -webkit-tap-highlight-color: transparent;
}

#webgl-shell {
  position: relative;
  width: 100%;
  aspect-ratio: 1.12 / 1;
  border-radius: 16px;
  overflow: hidden;
  background: radial-gradient(circle at 50% 35%, #20462e 0%, #0d2115 100%);
  box-shadow: 0 22px 44px rgba(0, 0, 0, 0.34);
}

#webgl-shell[hidden],
#board-frame[hidden],
#promo-overlay[hidden],
#drag-ghost[hidden] {
  display: none;
}

#webgl-canvas {
  display: block;
  width: 100%;
  height: 100%;
  touch-action: none;
  cursor: pointer;
}

#board-frame {
  position: relative;
  padding: 10px;
  border-radius: 14px;
  background: var(--frame-bg, #183924);
  border: 2px solid var(--frame-border, #0f2416);
  box-shadow: 0 16px 32px rgba(0, 0, 0, 0.24);
}

#board-grid {
  display: grid;
  grid-template-columns: repeat(8, 1fr);
  grid-template-rows: repeat(8, 1fr);
  width: 100%;
  aspect-ratio: 1 / 1;
  border-radius: 8px;
  overflow: hidden;
  touch-action: none;
}

#board-grid.has-texture {
  background-size: 100% 100%;
}

.square {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  box-sizing: border-box;
}

.square.light { background-color: var(--sq-light, #e7efe0); }
.square.dark { background-color: var(--sq-dark, #8ca199); }
#board-grid.has-texture .square.light,
#board-grid.has-texture .square.dark { background-color: transparent; }

.square.last-move.light,
.square.last-move.dark { background-color: rgba(230, 225, 110, 0.48); }

.square.selected {
  box-shadow: inset 0 0 0 4px rgba(245, 158, 11, 0.92);
}

.square.hint-move {
  box-shadow: inset 0 0 0 4px rgba(56, 189, 248, 0.95);
}

.square.in-check::before {
  content: "";
  position: absolute;
  inset: 0;
  background: radial-gradient(circle, rgba(239, 68, 68, 0.9) 0%, rgba(185, 28, 28, 0) 76%);
}

.square.draggable { cursor: grab; }
.square.legal { cursor: pointer; }

.piece {
  position: relative;
  z-index: 2;
  width: 86%;
  height: 86%;
  pointer-events: none;
  filter: drop-shadow(0 3px 3px rgba(0, 0, 0, 0.32));
}

.piece img,
#drag-ghost img,
.promo-btn img,
.mini-piece img {
  display: block;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.piece.dragging-source { opacity: 0.25; }

.hint-dot {
  position: absolute;
  z-index: 3;
  width: 30%;
  height: 30%;
  border-radius: 50%;
  background: var(--dot-color, rgba(0, 0, 0, 0.28));
  pointer-events: none;
}

.hint-ring {
  position: absolute;
  z-index: 3;
  inset: 6%;
  border-radius: 50%;
  border: 5px solid var(--dot-color, rgba(0, 0, 0, 0.28));
  box-sizing: border-box;
  pointer-events: none;
}

.coord {
  position: absolute;
  z-index: 1;
  font-size: clamp(9px, 1.9vw, 12px);
  font-weight: 700;
  pointer-events: none;
  opacity: 0.85;
}
.coord-rank { top: 4px; left: 5px; }
.coord-file { bottom: 3px; right: 5px; }
.square.light .coord { color: var(--sq-dark, #8ca199); }
.square.dark .coord { color: var(--sq-light, #e7efe0); }

#drag-ghost {
  position: fixed;
  z-index: 9999;
  pointer-events: none;
  transform: translate(-50%, -50%) scale(1.18);
  filter: drop-shadow(0 10px 14px rgba(0, 0, 0, 0.42));
}

#promo-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 14px;
  background: rgba(15, 23, 42, 0.56);
  backdrop-filter: blur(4px);
}

#promo-dialog {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 16px;
  border-radius: 14px;
  background: var(--st-background-color, #ffffff);
  color: var(--st-text-color, #1f2937);
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.35);
}

#promo-title { font-size: 15px; font-weight: 700; }

#promo-choices {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.promo-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  width: 62px;
  height: 70px;
  padding: 6px;
  border: 2px solid var(--st-border-color, #cbd5e1);
  border-radius: 10px;
  background: var(--st-secondary-background-color, #f8fafc);
  color: inherit;
  cursor: pointer;
}

.promo-btn img { width: 40px; height: 40px; }
.promo-btn span { font-size: 11px; font-weight: 600; }

#promo-cancel {
  padding: 6px 16px;
  border: 1px solid var(--st-border-color, #cbd5e1);
  border-radius: 8px;
  background: transparent;
  color: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}
"""

_JS = """
const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];
const PROMO_PIECES = [
  ["q", "Queen"],
  ["r", "Rook"],
  ["b", "Bishop"],
  ["n", "Knight"],
];

const instances = new WeakMap();
let threePromise = null;
let roomEnvPromise = null;
let audioCtx = null;

function loadThree() {
  if (!threePromise) {
    threePromise = import("https://esm.sh/three@0.170.0").catch(() => null);
  }
  return threePromise;
}

function loadRoomEnv() {
  if (!roomEnvPromise) {
    roomEnvPromise = import(
      "https://esm.sh/three@0.170.0/examples/jsm/environments/RoomEnvironment.js"
    ).catch(() => null);
  }
  return roomEnvPromise;
}

function playMoveSound(isCapture) {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    if (!audioCtx) audioCtx = new Ctx();
    if (audioCtx.state === "suspended") audioCtx.resume();
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = isCapture ? "triangle" : "sine";
    osc.frequency.setValueAtTime(isCapture ? 240 : 170, now);
    osc.frequency.exponentialRampToValueAtTime(isCapture ? 75 : 55, now + 0.065);
    gain.gain.setValueAtTime(isCapture ? 0.22 : 0.16, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.075);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start(now);
    osc.stop(now + 0.08);
  } catch (_) {}
}

function loadThree() {
  if (!threePromise) {
    threePromise = import("https://esm.sh/three@0.170.0").catch(() => null);
  }
  return threePromise;
}

function getState(parentElement) {
  let s = instances.get(parentElement);
  if (!s) {
    s = {
      selected: null,
      lastFen: null,
      pendingPromo: null,
      drag: null,
      data: null,
      setTriggerValue: null,
      gl: null,
      rafId: null,
    };
    instances.set(parentElement, s);
  }
  return s;
}

function isOwnPiece(symbol, turn) {
  if (!symbol) return false;
  return turn === "w"
    ? symbol === symbol.toUpperCase()
    : symbol === symbol.toLowerCase();
}

function sqToGrid(sq) {
  return {
    file: FILES.indexOf(sq[0]),
    rank: parseInt(sq[1], 10) - 1,
  };
}

function gridToWorld(file, rank) {
  return { x: file - 3.5, z: 3.5 - rank };
}

// Create procedural wood-grain texture for maple/walnut tiles and frame.
function createWoodTexture(THREE, baseHex, grainHex, horizontal = false) {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 256, 256);

  ctx.strokeStyle = grainHex;
  for (let i = 0; i < 95; i++) {
    ctx.globalAlpha = 0.06 + Math.random() * 0.14;
    ctx.lineWidth = 0.8 + Math.random() * 2.2;
    ctx.beginPath();
    const pos = Math.random() * 256;
    if (horizontal) {
      ctx.moveTo(0, pos);
      ctx.bezierCurveTo(85, pos + (Math.random() - 0.5) * 10, 170, pos + (Math.random() - 0.5) * 10, 256, pos + (Math.random() - 0.5) * 6);
    } else {
      ctx.moveTo(pos, 0);
      ctx.bezierCurveTo(pos + (Math.random() - 0.5) * 10, 85, pos + (Math.random() - 0.5) * 10, 170, pos + (Math.random() - 0.5) * 6, 256);
    }
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Create procedural marble/stone canvas texture for authentic beveled tiles.
function createMarbleTexture(THREE, hex, isLight) {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");
  ctx.fillStyle = hex;
  ctx.fillRect(0, 0, 256, 256);

  // Subtle natural stone grain and veins.
  for (let i = 0; i < 1400; i++) {
    ctx.fillStyle = isLight ? "rgba(120,140,125,0.035)" : "rgba(255,255,255,0.035)";
    ctx.fillRect(Math.random() * 256, Math.random() * 256, 2, 2);
  }
  ctx.strokeStyle = isLight ? "rgba(140,160,145,0.16)" : "rgba(235,245,240,0.12)";
  ctx.lineWidth = 1.2;
  for (let v = 0; v < 4; v++) {
    ctx.beginPath();
    let x = Math.random() * 256;
    let y = Math.random() * 256;
    ctx.moveTo(x, y);
    for (let s = 0; s < 5; s++) {
      x += (Math.random() - 0.5) * 90;
      y += (Math.random() - 0.5) * 90;
      ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
  // Subtle inner bevel frame matching classic marble boards.
  ctx.strokeStyle = isLight ? "rgba(255,255,255,0.65)" : "rgba(255,255,255,0.22)";
  ctx.lineWidth = 8;
  ctx.strokeRect(8, 8, 240, 240);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Create border rim texture with crisp a-h and 1-8 coordinates.
function createCoordTexture(THREE, bgHex, label, flipText) {
  const c = document.createElement("canvas");
  c.width = 128;
  c.height = 128;
  const ctx = c.getContext("2d");
  ctx.fillStyle = bgHex;
  ctx.fillRect(0, 0, 128, 128);
  if (label) {
    ctx.save();
    ctx.translate(64, 64);
    if (flipText) ctx.rotate(Math.PI);
    ctx.fillStyle = "rgba(226, 236, 224, 0.85)";
    ctx.font = "italic 600 52px Georgia, serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(label, 0, 0);
    ctx.restore();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// Build sculpted, high-detail 3D Staunton piece geometries.
function buildPieceGeometries(THREE) {
  const makeLathe = (pts) => {
    const v = pts.map(([r, y]) => new THREE.Vector2(r, y));
    return new THREE.LatheGeometry(v, 48);
  };

  const feltGeo = new THREE.CylinderGeometry(0.325, 0.33, 0.015, 32);

  const pawnGeo = makeLathe([
    [0.0, 0.01], [0.31, 0.01], [0.325, 0.05], [0.315, 0.09], [0.25, 0.13],
    [0.27, 0.165], [0.24, 0.20], [0.16, 0.27], [0.115, 0.45], [0.10, 0.58],
    [0.205, 0.625], [0.19, 0.655], [0.11, 0.69], [0.165, 0.78],
    [0.175, 0.85], [0.135, 0.92], [0.07, 0.955], [0.0, 0.965],
  ]);

  const rookBase = makeLathe([
    [0.0, 0.01], [0.34, 0.01], [0.355, 0.06], [0.34, 0.10], [0.27, 0.145],
    [0.295, 0.185], [0.22, 0.25], [0.185, 0.48], [0.17, 0.72],
    [0.24, 0.78], [0.255, 0.82], [0.255, 0.96], [0.165, 0.96],
    [0.165, 0.87], [0.0, 0.87],
  ]);

  const bishopBase = makeLathe([
    [0.0, 0.01], [0.335, 0.01], [0.35, 0.06], [0.335, 0.10], [0.265, 0.145],
    [0.29, 0.185], [0.20, 0.26], [0.13, 0.58], [0.22, 0.64], [0.20, 0.68],
    [0.13, 0.72], [0.205, 0.88], [0.18, 1.02], [0.10, 1.14],
    [0.05, 1.18], [0.068, 1.24], [0.04, 1.28], [0.0, 1.29],
  ]);

  const queenBase = makeLathe([
    [0.0, 0.01], [0.36, 0.01], [0.375, 0.065], [0.36, 0.11], [0.285, 0.16],
    [0.315, 0.205], [0.21, 0.29], [0.14, 0.74], [0.245, 0.81], [0.225, 0.855],
    [0.15, 0.90], [0.22, 1.08], [0.26, 1.18], [0.18, 1.22],
    [0.12, 1.28], [0.0, 1.31],
  ]);

  const kingBase = makeLathe([
    [0.0, 0.01], [0.37, 0.01], [0.385, 0.065], [0.37, 0.11], [0.295, 0.165],
    [0.325, 0.21], [0.22, 0.30], [0.15, 0.82], [0.255, 0.89], [0.235, 0.935],
    [0.16, 0.98], [0.245, 1.21], [0.21, 1.28], [0.10, 1.31], [0.0, 1.32],
  ]);

  const knightBase = makeLathe([
    [0.0, 0.01], [0.345, 0.01], [0.36, 0.06], [0.345, 0.10], [0.275, 0.15],
    [0.30, 0.19], [0.235, 0.27], [0.0, 0.28],
  ]);

  // Sculpted Staunton Knight profile with curved neck, brow, and muzzle.
  const horseShape = new THREE.Shape();
  horseShape.moveTo(-0.18, 0.24);
  horseShape.quadraticCurveTo(-0.24, 0.56, -0.14, 0.88);
  horseShape.quadraticCurveTo(-0.08, 1.06, -0.02, 1.14);
  horseShape.lineTo(0.05, 1.05);
  horseShape.quadraticCurveTo(0.18, 1.02, 0.28, 0.86);
  horseShape.lineTo(0.32, 0.77);
  horseShape.quadraticCurveTo(0.27, 0.69, 0.20, 0.68);
  horseShape.quadraticCurveTo(0.12, 0.74, 0.06, 0.66);
  horseShape.quadraticCurveTo(0.21, 0.48, 0.19, 0.24);
  horseShape.closePath();
  const horseGeo = new THREE.ExtrudeGeometry(horseShape, {
    depth: 0.15,
    bevelEnabled: true,
    bevelThickness: 0.065,
    bevelSize: 0.055,
    bevelSegments: 6,
  });
  horseGeo.translate(0, 0, -0.075);

  const earGeo = new THREE.ConeGeometry(0.042, 0.14, 12);

  return {
    feltGeo,
    pawnGeo,
    rookBase,
    bishopBase,
    queenBase,
    kingBase,
    knightBase,
    horseGeo,
    earGeo,
  };
}

function createPieceMesh(THREE, geos, symbol, mat, feltMat) {
  const group = new THREE.Group();
  const type = symbol.toLowerCase();
  const isWhite = symbol === symbol.toUpperCase();

  const felt = new THREE.Mesh(geos.feltGeo, feltMat);
  felt.position.y = 0.006;
  group.add(felt);

  const add = (geo, x = 0, y = 0, z = 0, rotY = 0) => {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.rotation.y = rotY;
    m.castShadow = true;
    m.receiveShadow = true;
    group.add(m);
    return m;
  };

  if (type === "p") {
    add(geos.pawnGeo);
  } else if (type === "r") {
    add(geos.rookBase);
    const merlon = new THREE.BoxGeometry(0.095, 0.10, 0.095);
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      add(merlon, Math.cos(a) * 0.20, 1.0, Math.sin(a) * 0.20, -a);
    }
  } else if (type === "n") {
    add(geos.knightBase);
    const headGroup = new THREE.Group();
    const head = new THREE.Mesh(geos.horseGeo, mat);
    head.castShadow = true;
    head.receiveShadow = true;
    headGroup.add(head);

    const earL = new THREE.Mesh(geos.earGeo, mat);
    earL.position.set(-0.02, 1.13, 0.06);
    earL.rotation.z = 0.18;
    earL.castShadow = true;
    headGroup.add(earL);

    const earR = new THREE.Mesh(geos.earGeo, mat);
    earR.position.set(-0.02, 1.13, -0.06);
    earR.rotation.z = 0.18;
    earR.castShadow = true;
    headGroup.add(earR);

    headGroup.rotation.y = isWhite ? Math.PI / 2 : -Math.PI / 2;
    group.add(headGroup);
  } else if (type === "b") {
    add(geos.bishopBase);
  } else if (type === "q") {
    add(geos.queenBase);
    add(new THREE.SphereGeometry(0.06, 18, 18), 0, 1.36, 0);
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      add(
        new THREE.SphereGeometry(0.033, 12, 12),
        Math.cos(a) * 0.215,
        1.22,
        Math.sin(a) * 0.215
      );
    }
  } else if (type === "k") {
    add(geos.kingBase);
    add(new THREE.BoxGeometry(0.075, 0.25, 0.075), 0, 1.43, 0);
    add(new THREE.BoxGeometry(0.21, 0.07, 0.075), 0, 1.46, 0);
  }

  return group;
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  if (!data) return;

  const state = getState(parentElement);
  state.data = data;
  state.setTriggerValue = setTriggerValue;

  const webglShell = parentElement.querySelector("#webgl-shell");
  const wrapper = parentElement.querySelector("#chess-wrapper");
  if (wrapper && data.board_size) {
    wrapper.style.maxWidth = `${data.board_size}px`;
  }
  const canvas = parentElement.querySelector("#webgl-canvas");
  const boardFrame = parentElement.querySelector("#board-frame");
  const grid = parentElement.querySelector("#board-grid");
  const ghost = parentElement.querySelector("#drag-ghost");
  const promoOverlay = parentElement.querySelector("#promo-overlay");
  const promoChoices = parentElement.querySelector("#promo-choices");
  const promoCancel = parentElement.querySelector("#promo-cancel");
  if (!webglShell || !canvas || !boardFrame || !grid || !promoOverlay) return;

  if (state.lastFen !== data.fen) {
    state.selected = null;
    state.pendingPromo = null;
    state.drag = null;
    state.lastFen = data.fen;
    if (ghost) ghost.hidden = true;
  }

  const emitMove = (from, to, promo = "") => {
    state.selected = null;
    state.pendingPromo = null;
    renderPromo();
    state.setTriggerValue("move", from + to + promo);
  };

  const tryMove = (from, to) => {
    const d = state.data;
    const targets = d.legal_moves[from] || [];
    if (!targets.includes(to)) return false;
    const promoSet = new Set(d.promotion_moves || []);
    if (promoSet.has(from + to)) {
      state.pendingPromo = { from, to };
      renderPromo();
      return true;
    }
    emitMove(from, to);
    return true;
  };

  const renderPromo = () => {
    if (!state.pendingPromo) {
      promoOverlay.hidden = true;
      return;
    }
    const d = state.data;
    promoOverlay.hidden = false;
    promoChoices.replaceChildren();
    for (const [code, label] of PROMO_PIECES) {
      const symbol = d.turn === "w" ? code.toUpperCase() : code;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "promo-btn";
      btn.innerHTML = `<img src="${d.pieces_svg[symbol]}" alt="" /><span>${label}</span>`;
      btn.onclick = () => emitMove(state.pendingPromo.from, state.pendingPromo.to, code);
      promoChoices.appendChild(btn);
    }
  };

  promoCancel.onclick = () => {
    state.pendingPromo = null;
    state.selected = null;
    renderPromo();
    if (state.gl) state.gl.syncSelection();
  };

  // -------------------------------------------------------------------------
  // 2D Fallback Renderer (used when 3D toggle is off or WebGL unavailable)
  // -------------------------------------------------------------------------
  const render2D = () => {
    webglShell.hidden = true;
    boardFrame.hidden = false;

    const theme = data.theme;
    boardFrame.style.setProperty("--sq-light", theme.light);
    boardFrame.style.setProperty("--sq-dark", theme.dark);
    boardFrame.style.setProperty("--frame-bg", theme.frame);
    boardFrame.style.setProperty("--frame-border", theme.frameBorder);
    boardFrame.style.setProperty("--dot-color", theme.dot);

    if (data.board_texture) {
      grid.classList.add("has-texture");
      grid.style.backgroundImage = `url("${data.board_texture}")`;
    } else {
      grid.classList.remove("has-texture");
      grid.style.backgroundImage = "";
    }

    const legalTargets = new Set(
      state.selected ? data.legal_moves[state.selected] || [] : []
    );
    const lastFrom = data.last_move ? data.last_move.from : null;
    const lastTo = data.last_move ? data.last_move.to : null;
    const hintFrom = data.hint_move ? data.hint_move.from : null;
    const hintTo = data.hint_move ? data.hint_move.to : null;

    grid.replaceChildren();
    for (let row = 0; row < 8; row++) {
      for (let col = 0; col < 8; col++) {
        const fileIdx = data.flipped ? 7 - col : col;
        const rankIdx = data.flipped ? row : 7 - row;
        const sq = `${FILES[fileIdx]}${rankIdx + 1}`;
        const symbol = data.squares[sq] || null;
        const isLight = (fileIdx + rankIdx) % 2 === 1;
        const isLegal = legalTargets.has(sq);
        const canPick =
          !data.game_over &&
          isOwnPiece(symbol, data.turn) &&
          (data.legal_moves[sq] || []).length > 0;

        const cell = document.createElement("div");
        cell.className = `square ${isLight ? "light" : "dark"}`;
        cell.dataset.sq = sq;
        if (sq === lastFrom || sq === lastTo) cell.classList.add("last-move");
        if (sq === hintFrom || sq === hintTo) cell.classList.add("hint-move");
        if (sq === state.selected) cell.classList.add("selected");
        if (sq === data.check_sq) cell.classList.add("in-check");
        if (canPick) cell.classList.add("draggable");
        if (isLegal) cell.classList.add("legal");

        if (col === 0) {
          const r = document.createElement("span");
          r.className = "coord coord-rank";
          r.textContent = String(rankIdx + 1);
          cell.appendChild(r);
        }
        if (row === 7) {
          const f = document.createElement("span");
          f.className = "coord coord-file";
          f.textContent = FILES[fileIdx];
          cell.appendChild(f);
        }
        if (symbol) {
          const p = document.createElement("div");
          p.className = "piece";
          p.innerHTML = `<img src="${data.pieces_svg[symbol]}" alt="" draggable="false" />`;
          cell.appendChild(p);
        }
        if (isLegal) {
          const h = document.createElement("span");
          h.className = symbol ? "hint-ring" : "hint-dot";
          cell.appendChild(h);
        }
        cell.onclick = () => {
          if (data.game_over || state.pendingPromo) return;
          if (state.selected && tryMove(state.selected, sq)) return;
          if (sq === state.selected) state.selected = null;
          else if (canPick) state.selected = sq;
          else state.selected = null;
          render2D();
        };
        grid.appendChild(cell);
      }
    }
    renderPromo();
  };

  if (!data.is_3d) {
    render2D();
    return;
  }

  // -------------------------------------------------------------------------
  // Real Three.js 3D WebGL Renderer
  // -------------------------------------------------------------------------
  Promise.all([loadThree(), loadRoomEnv()]).then(([THREE, RoomEnvMod]) => {
    if (!THREE) {
      render2D();
      return;
    }

    webglShell.hidden = false;
    boardFrame.hidden = true;

    if (!state.gl) {
      const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.08;

      const scene = new THREE.Scene();
      if (RoomEnvMod && RoomEnvMod.RoomEnvironment) {
        const pmrem = new THREE.PMREMGenerator(renderer);
        scene.environment = pmrem.fromScene(
          new RoomEnvMod.RoomEnvironment(),
          0.04
        ).texture;
        scene.environmentIntensity = 0.48;
      }
      const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 100);

      // Top-left moody studio lighting matching studio wood photography.
      scene.add(new THREE.HemisphereLight(0xfff4e6, 0x161618, 0.72));
      const keyLight = new THREE.DirectionalLight(0xfff0db, 2.35);
      keyLight.position.set(-7.5, 11.2, 5.5);
      keyLight.castShadow = true;
      keyLight.shadow.mapSize.set(2048, 2048);
      keyLight.shadow.camera.near = 2;
      keyLight.shadow.camera.far = 28;
      const d = 8.2;
      keyLight.shadow.camera.left = -d;
      keyLight.shadow.camera.right = d;
      keyLight.shadow.camera.top = d;
      keyLight.shadow.camera.bottom = -d;
      keyLight.shadow.bias = -0.0005;
      scene.add(keyLight);

      const rimLight = new THREE.DirectionalLight(0xcbd5e1, 0.32);
      rimLight.position.set(7, 5, -5);
      scene.add(rimLight);

      // Matte dark studio table beneath the board and captured pieces.
      const tableMat = new THREE.MeshStandardMaterial({
        color: 0x1d1d1f,
        roughness: 0.92,
        metalness: 0.02,
      });
      const tableMesh = new THREE.Mesh(
        new THREE.PlaneGeometry(40, 40),
        tableMat
      );
      tableMesh.rotation.x = -Math.PI / 2;
      tableMesh.position.y = -0.39;
      tableMesh.receiveShadow = true;
      scene.add(tableMesh);

      const geos = buildPieceGeometries(THREE);
      const whiteWoodBump = createWoodTexture(THREE, "#ffffff", "#d0c8be", false);
      const whiteMat = new THREE.MeshPhysicalMaterial({
        color: 0xe6d3ad,
        roughness: 0.34,
        metalness: 0.04,
        clearcoat: 0.38,
        clearcoatRoughness: 0.28,
        bumpMap: whiteWoodBump,
        bumpScale: 0.008,
      });
      const blackMat = new THREE.MeshPhysicalMaterial({
        color: 0x453533,
        roughness: 0.38,
        metalness: 0.05,
        clearcoat: 0.35,
        clearcoatRoughness: 0.30,
        bumpMap: whiteWoodBump,
        bumpScale: 0.008,
      });
      const feltMat = new THREE.MeshStandardMaterial({
        color: 0x1b4332,
        roughness: 0.95,
      });

      const boardGroup = new THREE.Group();
      scene.add(boardGroup);

      const tiles = {};
      const borderGroup = new THREE.Group();
      boardGroup.add(borderGroup);

      const tileGeo = new THREE.BoxGeometry(0.99, 0.18, 0.99);
      for (let f = 0; f < 8; f++) {
        for (let r = 0; r < 8; r++) {
          const sq = `${FILES[f]}${r + 1}`;
          const pos = gridToWorld(f, r);
          const mesh = new THREE.Mesh(
            tileGeo,
            new THREE.MeshStandardMaterial({ roughness: 0.42, metalness: 0.03 })
          );
          mesh.position.set(pos.x, -0.09, pos.z);
          mesh.receiveShadow = true;
          mesh.userData = { sq };
          boardGroup.add(mesh);
          tiles[sq] = mesh;
        }
      }

      // Highlight overlays & legal move markers.
      const overlayGroup = new THREE.Group();
      boardGroup.add(overlayGroup);
      const pieceGroup = new THREE.Group();
      boardGroup.add(pieceGroup);
      const capturedGroup = new THREE.Group();
      boardGroup.add(capturedGroup);

      const raycaster = new THREE.Raycaster();
      const pointer = new THREE.Vector2();
      const dragPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.25);

      let pieceMeshes = {};
      let activeAnim = null;
      let dragging = null;
      let themeKey = "";
      let flippedCache = null;

      const resize = () => {
        const w = webglShell.clientWidth || 540;
        const h = webglShell.clientHeight || 500;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h, false);
      };
      const ro = new ResizeObserver(resize);
      ro.observe(webglShell);
      resize();

      const updateThemeAndBorders = (d) => {
        const key = `${d.theme.frame}|${d.theme.light}|${d.theme.dark}|${d.flipped}`;
        if (themeKey === key) return;
        themeKey = key;

        webglShell.style.background =
          d.theme.studioBg ||
          `radial-gradient(circle at 50% 35%, ${d.theme.frame} 0%, ${d.theme.frameDepth} 100%)`;

        tableMat.color.set(d.theme.tableColor || "#1a1a1c");

        // Update 3D piece colors and finish to match the selected board theme.
        whiteMat.color.set(d.theme.whitePiece || "#e6d3ad");
        blackMat.color.set(d.theme.blackPiece || "#453533");
        whiteMat.roughness = d.theme.pieceRoughness ?? 0.34;
        blackMat.roughness = (d.theme.pieceRoughness ?? 0.34) + 0.04;
        whiteMat.metalness = d.theme.pieceMetalness ?? 0.06;
        blackMat.metalness = d.theme.pieceMetalness ?? 0.06;

        const isWood = d.theme.surfaceMode === "wood";
        const lightTex = isWood
          ? createWoodTexture(THREE, d.theme.light, d.theme.grainLight || "#b89668", false)
          : createMarbleTexture(THREE, d.theme.light, true);
        const darkTex = isWood
          ? createWoodTexture(THREE, d.theme.dark, d.theme.grainDark || "#4a2e1b", false)
          : createMarbleTexture(THREE, d.theme.dark, false);
        for (let f = 0; f < 8; f++) {
          for (let r = 0; r < 8; r++) {
            const sq = `${FILES[f]}${r + 1}`;
            const isLight = (f + r) % 2 === 1;
            const mat = tiles[sq].material;
            mat.map = isLight ? lightTex : darkTex;
            mat.roughness = isWood ? 0.56 : 0.42;
            mat.needsUpdate = true;
          }
        }

        // Rebuild outer border slab & coordinate labels (clean wood rim for Studio wood).
        borderGroup.clear();
        const baseMat = isWood
          ? new THREE.MeshStandardMaterial({
              map: createWoodTexture(THREE, d.theme.frame, d.theme.frameDepth, true),
              roughness: 0.62,
            })
          : new THREE.MeshStandardMaterial({ color: d.theme.frameDepth, roughness: 0.65 });
        const baseSlab = new THREE.Mesh(
          new THREE.BoxGeometry(9.3, 0.38, 9.3),
          baseMat
        );
        baseSlab.position.set(0, -0.20, 0);
        baseSlab.castShadow = true;
        baseSlab.receiveShadow = true;
        borderGroup.add(baseSlab);

        if (!isWood) {
          const rimGeo = new THREE.BoxGeometry(1.0, 0.22, 0.52);
          for (let i = 0; i < 8; i++) {
            const pos = i - 3.5;
            const fileLbl = FILES[i];
            const rankLbl = String(i + 1);
            const fBot = new THREE.Mesh(rimGeo, new THREE.MeshStandardMaterial({
              map: createCoordTexture(THREE, d.theme.frame, fileLbl, d.flipped),
              roughness: 0.55,
            }));
            fBot.position.set(pos, -0.09, 4.26);
            borderGroup.add(fBot);

            const fTop = new THREE.Mesh(rimGeo, new THREE.MeshStandardMaterial({
              map: createCoordTexture(THREE, d.theme.frame, fileLbl, d.flipped),
              roughness: 0.55,
            }));
            fTop.position.set(pos, -0.09, -4.26);
            borderGroup.add(fTop);

            const rSideGeo = new THREE.BoxGeometry(0.52, 0.22, 1.0);
            const rLeft = new THREE.Mesh(rSideGeo, new THREE.MeshStandardMaterial({
              map: createCoordTexture(THREE, d.theme.frame, rankLbl, d.flipped),
              roughness: 0.55,
            }));
            rLeft.position.set(-4.26, -0.09, 3.5 - i);
            borderGroup.add(rLeft);

            const rRight = new THREE.Mesh(rSideGeo, new THREE.MeshStandardMaterial({
              map: createCoordTexture(THREE, d.theme.frame, rankLbl, d.flipped),
              roughness: 0.55,
            }));
            rRight.position.set(4.26, -0.09, 3.5 - i);
            borderGroup.add(rRight);
          }
        }
      };

      const syncSelection = () => {
        const d = state.data;
        overlayGroup.clear();

        const addSquareHighlight = (sq, color, opacity, y = 0.008) => {
          const { file, rank } = sqToGrid(sq);
          const pos = gridToWorld(file, rank);
          const m = new THREE.Mesh(
            new THREE.PlaneGeometry(0.95, 0.95),
            new THREE.MeshBasicMaterial({ color, transparent: true, opacity })
          );
          m.rotation.x = -Math.PI / 2;
          m.position.set(pos.x, y, pos.z);
          overlayGroup.add(m);
        };

        if (d.last_move) {
          addSquareHighlight(d.last_move.from, 0xfacc15, 0.28);
          addSquareHighlight(d.last_move.to, 0xfacc15, 0.36);
        }
        if (d.hint_move) {
          addSquareHighlight(d.hint_move.from, 0x38bdf8, 0.45, 0.011);
          addSquareHighlight(d.hint_move.to, 0x38bdf8, 0.52, 0.011);
        }
        if (d.check_sq) {
          addSquareHighlight(d.check_sq, 0xef4444, 0.52, 0.012);
        }
        if (state.selected) {
          addSquareHighlight(state.selected, 0xf59e0b, 0.45, 0.014);
          const targets = d.legal_moves[state.selected] || [];
          for (const t of targets) {
            const { file, rank } = sqToGrid(t);
            const pos = gridToWorld(file, rank);
            const hasEnemy = Boolean(d.squares[t]);
            const geo = hasEnemy
              ? new THREE.RingGeometry(0.32, 0.43, 28)
              : new THREE.CircleGeometry(0.16, 24);
            const marker = new THREE.Mesh(
              geo,
              new THREE.MeshBasicMaterial({ color: 0x16a34a, transparent: true, opacity: 0.72 })
            );
            marker.rotation.x = -Math.PI / 2;
            marker.position.set(pos.x, 0.018, pos.z);
            overlayGroup.add(marker);
          }
        }
      };

      const syncPieces = (d, animateMove) => {
        pieceGroup.clear();
        pieceMeshes = {};
        for (const [sq, sym] of Object.entries(d.squares)) {
          const isWhite = sym === sym.toUpperCase();
          const mesh = createPieceMesh(THREE, geos, sym, isWhite ? whiteMat : blackMat, feltMat);
          const { file, rank } = sqToGrid(sq);
          const pos = gridToWorld(file, rank);
          mesh.position.set(pos.x, 0, pos.z);
          mesh.userData = { sq, symbol: sym };
          pieceGroup.add(mesh);
          pieceMeshes[sq] = mesh;
        }

        // Render captured pieces neatly on the dark studio table beside the board.
        capturedGroup.clear();
        const placeCapturedRow = (list, sideSign) => {
          list.forEach((sym, idx) => {
            const isWhite = sym === sym.toUpperCase();
            const mesh = createPieceMesh(THREE, geos, sym, isWhite ? whiteMat : blackMat, feltMat);
            const colOffset = Math.floor(idx / 8) * 0.72;
            const rowIdx = idx % 8;
            const x = sideSign * (5.45 + colOffset);
            const z = (rowIdx - 3.5) * 0.88;
            mesh.position.set(x, -0.39, z);
            capturedGroup.add(mesh);
          });
        };
        const leftSign = d.flipped ? 1 : -1;
        placeCapturedRow(d.captured_white || [], leftSign);
        placeCapturedRow(d.captured_black || [], -leftSign);

        if (animateMove && d.last_move && pieceMeshes[d.last_move.to]) {
          const fromPos = gridToWorld(...Object.values(sqToGrid(d.last_move.from)));
          const toPos = gridToWorld(...Object.values(sqToGrid(d.last_move.to)));
          const moved = pieceMeshes[d.last_move.to];
          moved.position.set(fromPos.x, 0, fromPos.z);
          activeAnim = {
            mesh: moved,
            fromX: fromPos.x,
            fromZ: fromPos.z,
            toX: toPos.x,
            toZ: toPos.z,
            start: performance.now(),
            duration: 360,
          };
        }
      };

      const updateCamera = (flipped) => {
        if (flippedCache === flipped) return;
        flippedCache = flipped;
        if (flipped) {
          camera.position.set(0, 10.6, -10.0);
        } else {
          camera.position.set(0, 10.6, 10.0);
        }
        camera.lookAt(0, 0.15, 0);
      };

      const setPointer = (e) => {
        const rect = canvas.getBoundingClientRect();
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, camera);
      };

      const pickSquare = () => {
        const hits = raycaster.intersectObjects(Object.values(tiles), false);
        return hits.length > 0 ? hits[0].object.userData.sq : null;
      };

      canvas.onpointerdown = (e) => {
        const d = state.data;
        if (d.game_over || state.pendingPromo) return;
        setPointer(e);
        const sq = pickSquare();
        if (!sq) return;

        const isTarget =
          state.selected && (d.legal_moves[state.selected] || []).includes(sq);
        const sym = d.squares[sq];
        const canPick =
          isOwnPiece(sym, d.turn) && (d.legal_moves[sq] || []).length > 0;

        if (isTarget) {
          dragging = { pointerId: e.pointerId, from: sq, tapOnly: true };
          return;
        }
        if (canPick && pieceMeshes[sq]) {
          dragging = {
            pointerId: e.pointerId,
            from: sq,
            tapOnly: false,
            active: false,
            wasSelected: state.selected === sq,
            startX: e.clientX,
            startY: e.clientY,
          };
          state.selected = sq;
          syncSelection();
          try { canvas.setPointerCapture(e.pointerId); } catch (_) {}
          return;
        }
        state.selected = null;
        syncSelection();
      };

      canvas.onpointermove = (e) => {
        if (!dragging || dragging.tapOnly || dragging.pointerId !== e.pointerId) return;
        if (!dragging.active && Math.hypot(e.clientX - dragging.startX, e.clientY - dragging.startY) < 6) {
          return;
        }
        dragging.active = true;
        setPointer(e);
        const hitPt = new THREE.Vector3();
        if (raycaster.ray.intersectPlane(dragPlane, hitPt) && pieceMeshes[dragging.from]) {
          pieceMeshes[dragging.from].position.set(hitPt.x, 0.35, hitPt.z);
        }
      };

      const finishPointer = (e) => {
        if (!dragging || dragging.pointerId !== e.pointerId) return;
        const drag = dragging;
        dragging = null;
        try {
          if (canvas.hasPointerCapture(e.pointerId)) canvas.releasePointerCapture(e.pointerId);
        } catch (_) {}

        setPointer(e);
        const sq = pickSquare();

        if (drag.tapOnly) {
          tryMove(state.selected, drag.from);
          return;
        }

        if (drag.active) {
          if (sq && sq !== drag.from && tryMove(drag.from, sq)) return;
          // Snap piece back cleanly to its square.
          const mesh = pieceMeshes[drag.from];
          if (mesh) {
            const { file, rank } = sqToGrid(drag.from);
            const pos = gridToWorld(file, rank);
            mesh.position.set(pos.x, 0, pos.z);
          }
          return;
        }

        if (drag.wasSelected) {
          state.selected = null;
          syncSelection();
        }
      };

      canvas.onpointerup = finishPointer;
      canvas.onpointercancel = () => {
        dragging = null;
        syncPieces(state.data, false);
        syncSelection();
      };

      const animate = (now) => {
        state.rafId = requestAnimationFrame(animate);
        // Smooth 3D move arc animation.
        if (activeAnim) {
          const t = Math.min(1, (now - activeAnim.start) / activeAnim.duration);
          const ease = 1 - Math.pow(1 - t, 3);
          activeAnim.mesh.position.x =
            activeAnim.fromX + (activeAnim.toX - activeAnim.fromX) * ease;
          activeAnim.mesh.position.z =
            activeAnim.fromZ + (activeAnim.toZ - activeAnim.fromZ) * ease;
          activeAnim.mesh.position.y = Math.sin(t * Math.PI) * 0.65;
          if (t >= 1) {
            activeAnim.mesh.position.set(activeAnim.toX, 0, activeAnim.toZ);
            activeAnim = null;
          }
        }
        // Subtle 3D lift & gentle breathing on the selected piece.
        for (const [sq, mesh] of Object.entries(pieceMeshes)) {
          if (activeAnim && activeAnim.mesh === mesh) continue;
          if (dragging && dragging.active && dragging.from === sq) continue;
          const targetY = sq === state.selected ? 0.24 + Math.sin(now * 0.006) * 0.05 : 0;
          mesh.position.y += (targetY - mesh.position.y) * 0.22;
        }
        renderer.render(scene, camera);
      };
      state.rafId = requestAnimationFrame(animate);

      state.gl = {
        sync: (d, fenChanged) => {
          updateCamera(d.flipped);
          updateThemeAndBorders(d);
          syncPieces(d, fenChanged);
          syncSelection();
        },
        syncSelection,
        dispose: () => {
          ro.disconnect();
          if (state.rafId) cancelAnimationFrame(state.rafId);
          renderer.dispose();
        },
      };
    }

    const fenChanged = state.lastAnimatedFen !== data.fen;
    if (fenChanged && data.last_move && data.sound_enabled) {
      playMoveSound(Boolean(data.was_capture));
    }
    state.gl.sync(data, fenChanged);
    state.lastAnimatedFen = data.fen;
    renderPromo();
  });

  return () => {
    if (state.gl) {
      state.gl.dispose();
      state.gl = null;
    }
    instances.delete(parentElement);
  };
}
"""

_CHESS_BOARD_COMPONENT = st.components.v2.component(
    "touch_chess_board",
    html=_HTML,
    css=_CSS,
    js=_JS,
    isolate_styles=True,
)


def _captured_symbols(board: chess.Board) -> tuple[list[str], list[str]]:
    """Return captured white piece symbols and captured black piece symbols."""
    start_counts = {
        chess.QUEEN: 1,
        chess.ROOK: 2,
        chess.BISHOP: 2,
        chess.KNIGHT: 2,
        chess.PAWN: 8,
    }
    captured_white: list[str] = []
    captured_black: list[str] = []
    for ptype, start in start_counts.items():
        w_missing = max(0, start - len(board.pieces(ptype, chess.WHITE)))
        b_missing = max(0, start - len(board.pieces(ptype, chess.BLACK)))
        sym_w = chess.Piece(ptype, chess.WHITE).symbol()
        sym_b = chess.Piece(ptype, chess.BLACK).symbol()
        captured_white.extend([sym_w] * w_missing)
        captured_black.extend([sym_b] * b_missing)
    return captured_white, captured_black


def _serialize_board(
    board: chess.Board,
    *,
    flipped: bool,
    theme: str,
    is_3d: bool,
    board_size: int,
    hint_move: dict[str, str] | None = None,
    sound_enabled: bool = True,
) -> dict[str, Any]:
    squares = {
        chess.square_name(sq): piece.symbol()
        for sq, piece in board.piece_map().items()
    }

    legal_moves: dict[str, list[str]] = {}
    promotion_moves: set[str] = set()
    for move in board.legal_moves:
        src = chess.square_name(move.from_square)
        dst = chess.square_name(move.to_square)
        legal_moves.setdefault(src, [])
        if dst not in legal_moves[src]:
            legal_moves[src].append(dst)
        if move.promotion is not None:
            promotion_moves.add(src + dst)

    last_move = None
    was_capture = False
    if board.move_stack:
        peek = board.peek()
        last_move = {
            "from": chess.square_name(peek.from_square),
            "to": chess.square_name(peek.to_square),
        }
        board.pop()
        was_capture = board.is_capture(peek)
        board.push(peek)

    check_sq = None
    if board.is_check():
        king_sq = board.king(board.turn)
        if king_sq is not None:
            check_sq = chess.square_name(king_sq)

    captured_white, captured_black = _captured_symbols(board)

    return {
        "fen": board.fen(),
        "squares": squares,
        "captured_white": captured_white,
        "captured_black": captured_black,
        "legal_moves": legal_moves,
        "promotion_moves": sorted(promotion_moves),
        "turn": "w" if board.turn == chess.WHITE else "b",
        "flipped": flipped,
        "is_3d": is_3d,
        "board_size": board_size,
        "last_move": last_move,
        "was_capture": was_capture,
        "hint_move": hint_move,
        "sound_enabled": sound_enabled,
        "check_sq": check_sq,
        "game_over": board.is_game_over(),
        "theme": BOARD_THEMES.get(theme, BOARD_THEMES["Studio wood"]),
        "board_texture": BOARD_TEXTURES.get(theme, ""),
        "pieces_svg": PIECE_SVGS,
    }


def render_chess_board(
    board: chess.Board,
    *,
    flipped: bool = False,
    theme: str = "Studio wood",
    is_3d: bool = True,
    board_size: int = 540,
    hint_move: dict[str, str] | None = None,
    sound_enabled: bool = True,
    key: str = "chess_board",
    on_move_change: Callable[[], None] | None = None,
) -> Any:
    """Render the interactive 3D/2D chessboard and return its component state."""
    return _CHESS_BOARD_COMPONENT(
        key=key,
        data=_serialize_board(
            board,
            flipped=flipped,
            theme=theme,
            is_3d=is_3d,
            board_size=board_size,
            hint_move=hint_move,
            sound_enabled=sound_enabled,
        ),
        on_move_change=on_move_change if on_move_change else (lambda: None),
        width="stretch",
    )


# ---------------------------------------------------------------------------
# 3D Landing Page Hero Component
# ---------------------------------------------------------------------------

_HERO_HTML = """
<div id="hero-scene">
  <div id="hero-card">
    <div id="hero-text">
      <div id="hero-pill">3D WEBGL CHESS</div>
      <h1>Step onto the 3D board.</h1>
      <p>Play 1v1 pass &amp; play or challenge the built-in bot on a sculpted 3D marble board.</p>
    </div>
    <div id="hero-stage" aria-hidden="true">
      <div id="mini-board"></div>
    </div>
  </div>
</div>
"""

_HERO_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: var(--st-font, system-ui, -apple-system, sans-serif);
}

#hero-scene { perspective: 1100px; padding: 6px 0 10px; }

#hero-card {
  display: grid;
  grid-template-columns: 1.25fr 1fr;
  align-items: center;
  gap: 20px;
  padding: 24px 26px;
  border-radius: 18px;
  background: radial-gradient(circle at 85% 20%, rgba(255, 255, 255, 0.14), transparent 55%),
    linear-gradient(135deg, var(--hero-bg-1, #0f2416), var(--hero-bg-2, #183924));
  color: #faf7f2;
  box-shadow: 0 22px 44px rgba(0, 0, 0, 0.28);
  transform-style: preserve-3d;
  transition: transform 180ms ease-out;
}

#hero-pill {
  display: inline-block;
  padding: 4px 10px;
  margin-bottom: 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  background: rgba(255, 255, 255, 0.14);
  border: 1px solid rgba(255, 255, 255, 0.22);
}

#hero-text h1 { margin: 0 0 8px; font-size: clamp(22px, 3.6vw, 32px); line-height: 1.12; font-weight: 800; }
#hero-text p { margin: 0; font-size: 14px; line-height: 1.45; color: rgba(250, 247, 242, 0.85); }

#hero-stage { display: flex; justify-content: center; align-items: center; perspective: 700px; }

#mini-board {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, 1fr);
  width: 176px;
  height: 176px;
  padding: 6px;
  border-radius: 12px;
  background: var(--frame-border, #0f2416);
  box-shadow: 0 12px 0 var(--frame-depth, #0a1910), 0 24px 32px rgba(0, 0, 0, 0.45);
  transform: rotateX(46deg) rotateZ(-28deg);
  transform-style: preserve-3d;
  animation: float-board 5s ease-in-out infinite;
}

@keyframes float-board {
  0%, 100% { transform: rotateX(46deg) rotateZ(-28deg) translateZ(0px); }
  50% { transform: rotateX(44deg) rotateZ(-24deg) translateZ(8px); }
}

.mini-sq { position: relative; display: flex; align-items: center; justify-content: center; }
.mini-sq.light { background: var(--sq-light, #e7efe0); }
.mini-sq.dark { background: var(--sq-dark, #8ca199); }

.mini-piece {
  width: 88%;
  height: 88%;
  filter: drop-shadow(0 6px 4px rgba(0, 0, 0, 0.45));
  animation: hero-piece-float 3s ease-in-out infinite;
  animation-delay: var(--hero-delay, 0s);
}
.mini-piece img { display: block; width: 100%; height: 100%; pointer-events: none; }

@keyframes hero-piece-float {
  0%, 100% { transform: rotateZ(24deg) rotateX(-38deg) translateY(-6px); }
  50% { transform: rotateZ(24deg) rotateX(-38deg) translateY(-12px) scale(1.06); }
}
"""

_HERO_JS = """
const SHOWCASE_PIECES = { "0,1": "k", "1,2": "q", "1,0": "n", "2,1": "N", "2,3": "Q", "3,2": "K" };

export default function (component) {
  const { data, parentElement } = component;
  if (!data) return;

  const card = parentElement.querySelector("#hero-card");
  const board = parentElement.querySelector("#mini-board");
  if (!card || !board) return;

  const theme = data.theme;
  card.style.setProperty("--hero-bg-1", theme.frameDepth || theme.frameBorder);
  card.style.setProperty("--hero-bg-2", theme.frame);
  card.style.setProperty("--sq-light", theme.light);
  card.style.setProperty("--sq-dark", theme.dark);
  card.style.setProperty("--frame-border", theme.frameBorder);
  card.style.setProperty("--frame-depth", theme.frameDepth || "#111");

  if (data.board_texture) {
    board.style.backgroundImage = `url("${data.board_texture}")`;
    board.style.backgroundSize = "200% 200%";
  } else {
    board.style.backgroundImage = "";
  }

  board.replaceChildren();
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      const sq = document.createElement("div");
      sq.className = `mini-sq ${(r + c) % 2 === 0 ? "light" : "dark"}`;
      if (data.board_texture) sq.style.background = "transparent";
      const symbol = SHOWCASE_PIECES[`${r},${c}`];
      if (symbol && data.pieces_svg[symbol]) {
        const piece = document.createElement("div");
        piece.className = "mini-piece";
        piece.style.setProperty("--hero-delay", `${((r + c) % 4) * 0.35}s`);
        piece.innerHTML = `<img src="${data.pieces_svg[symbol]}" alt="" draggable="false" />`;
        sq.appendChild(piece);
      }
      board.appendChild(sq);
    }
  }

  card.onpointermove = (e) => {
    const rect = card.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    card.style.transform = `rotateX(${(-y * 8).toFixed(2)}deg) rotateY(${(x * 10).toFixed(2)}deg)`;
  };
  card.onpointerleave = () => { card.style.transform = "rotateX(0deg) rotateY(0deg)"; };

  return () => { card.onpointermove = null; card.onpointerleave = null; };
}
"""

_HERO_3D_COMPONENT = st.components.v2.component(
    "chess_3d_hero",
    html=_HERO_HTML,
    css=_HERO_CSS,
    js=_HERO_JS,
    isolate_styles=True,
)


def render_3d_hero(*, theme: str = "Royal marble", key: str = "hero_3d") -> Any:
    """Render the interactive 3D chess hero banner for the landing page."""
    return _HERO_3D_COMPONENT(
        key=key,
        data={
            "theme": BOARD_THEMES.get(theme, BOARD_THEMES["Royal marble"]),
            "board_texture": BOARD_TEXTURES.get(theme, ""),
            "pieces_svg": PIECE_SVGS,
        },
        width="stretch",
    )
