// Optional PSD compiler using ag-psd (Node.js 20+ required).
// Usage: node scripts/build_psd.mjs <path/to/manifest.json> <path/to/output.psd>
import fs from "node:fs";
import path from "node:path";
import { writePsd } from "ag-psd";
import { createCanvas, loadImage } from "canvas";
import "ag-psd/initialize-canvas.js";

const [, , manifestPath, outputPath] = process.argv;
if (!manifestPath || !outputPath) {
  console.error("Usage: node scripts/build_psd.mjs <manifest.json> <output.psd>");
  process.exit(1);
}

const jobDir = path.dirname(path.resolve(manifestPath));
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const scaleDpi = Math.min(manifest.dpi || 300, 200);
const cw = Math.round(manifest.width_in * scaleDpi);
const ch = Math.round(manifest.height_in * scaleDpi);

function hexToRgb(hex) {
  const h = hex.replace("#", "");
  const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
  return {
    r: parseInt(full.slice(0, 2), 16),
    g: parseInt(full.slice(2, 4), 16),
    b: parseInt(full.slice(4, 6), 16),
  };
}

const ordered = [...manifest.layers].sort((a, b) => a.z_index - b.z_index);
const groups = new Map();

for (const layer of ordered) {
  if (!layer.visible) continue;
  const gName = layer.group || "Default";
  if (!groups.has(gName)) groups.set(gName, []);

  const left = Math.round(layer.bbox.x * cw);
  const top = Math.round(layer.bbox.y * ch);
  const boxW = Math.max(1, Math.round(layer.bbox.w * cw));
  const boxH = Math.max(1, Math.round(layer.bbox.h * ch));

  if (layer.kind === "text_label" && layer.text) {
    const style = layer.text_style || {};
    const rgb = hexToRgb(style.color_hex || "#111827");
    const fontSize = Math.round((style.font_size_pt || 14) * (scaleDpi / 72));
    groups.get(gName).push({
      name: layer.name || layer.id,
      left,
      top,
      opacity: layer.opacity ?? 1,
      text: {
        text: layer.text,
        transform: [1, 0, 0, 1, left, top + fontSize],
        style: {
          font: { name: style.font_family || "ArialMT" },
          fontSize,
          fillColor: rgb,
        },
      },
    });
  } else if (layer.asset_path) {
    const assetPath = path.isAbsolute(layer.asset_path)
      ? layer.asset_path
      : path.join(jobDir, layer.asset_path);
    if (!fs.existsSync(assetPath)) continue;
    const img = await loadImage(assetPath);
    const scale = Math.min(boxW / img.width, boxH / img.height);
    const drawW = layer.kind === "background" ? boxW : Math.max(1, Math.round(img.width * scale));
    const drawH = layer.kind === "background" ? boxH : Math.max(1, Math.round(img.height * scale));
    const ox = layer.kind === "background" ? 0 : Math.round((boxW - drawW) / 2);
    const oy = layer.kind === "background" ? 0 : Math.round((boxH - drawH) / 2);
    const c = createCanvas(drawW, drawH);
    const ctx = c.getContext("2d");
    ctx.drawImage(img, 0, 0, drawW, drawH);
    groups.get(gName).push({
      name: layer.name || layer.id,
      left: left + ox,
      top: top + oy,
      opacity: layer.opacity ?? 1,
      canvas: c,
    });
  }
}

const psd = {
  width: cw,
  height: ch,
  children: [...groups.entries()].map(([name, children]) => ({
    name,
    opened: true,
    children,
  })),
};

const buffer = writePsd(psd);
fs.writeFileSync(outputPath, Buffer.from(buffer));
console.log(`Wrote PSD: ${outputPath} (${buffer.byteLength} bytes)`);
