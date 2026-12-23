"""Canonical Pydantic v2 schema for scilayer v2 IllustrationManifest."""

from __future__ import annotations

import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

LayerKind = Literal[
    "background",
    "raster_object",
    "vector_svg",
    "vector_shape",
    "unit_group",
    "code_plot",
    "callout_leader",
    "text_label",
    "render_3d",
    "molecule",
]

GeneratorType = Literal[
    "code",
    "antigravity_svg",
    "nano_banana",
    "canva_ai",
    "qwen_cloud",
    "manual",
    "native_text",
    "pymol",
    "rdkit",
    "ase",
    "asset_lib",
]

TextRole = Literal["title", "panel_header", "heading", "body", "caption", "micro"]

LayerStatus = Literal["pending", "generated", "cleaned", "approved", "failed"]

ShapeType = Literal["rect", "rounded_rect", "ellipse", "diamond", "hexagon"]
LeaderStyle = Literal["straight", "elbow", "curve"]
LeaderArrow = Literal["none", "end", "start", "both", "inhibit"]
UnitLayoutMode = Literal["linear", "curve", "radial", "pseudo_3d_ring", "explicit"]

_HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})$")
_GREEN_KEYWORDS = (
    "green",
    "teal",
    "emerald",
    "chloroplast",
    "chlorophyll",
    "plant",
    "leaf",
    "leaves",
    "algae",
    "gfp",
    "cyan",
    "aqua",
    "mint",
    "jade",
    "moss",
    "fern",
    "f0",
)


def _check_hex(value: str) -> str:
    if not _HEX_RE.match(value):
        raise ValueError(f"Invalid hex color '{value}'. Expected #RRGGBB or #RGB.")
    if len(value) == 4:
        return "#" + "".join(ch * 2 for ch in value[1:]).upper()
    return value.upper()


def is_green_subject(text: str) -> bool:
    """Return True when a subject description likely contains green/teal/cyan hues."""
    low = text.lower()
    return any(re.search(rf"\b{re.escape(kw)}\b", low) for kw in _GREEN_KEYWORDS)


def select_chroma_hex(subject_hint: str) -> str:
    """Recommend #FF00FF magenta for green/teal subjects and #00FF00 green otherwise."""
    return "#FF00FF" if is_green_subject(subject_hint) else "#00FF00"


class BBox(BaseModel):
    """Normalized bounding box in [0.0, 1.0] canvas coordinates."""

    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    w: float = Field(gt=0.0, le=1.0)
    h: float = Field(gt=0.0, le=1.0)

    @model_validator(mode="after")
    def within_canvas(self) -> "BBox":
        if self.x + self.w > 1.001:
            raise ValueError(f"BBox exceeds right canvas edge (x={self.x}, w={self.w}).")
        if self.y + self.h > 1.001:
            raise ValueError(f"BBox exceeds bottom canvas edge (y={self.y}, h={self.h}).")
        return self

    def to_px(self, canvas_w: int, canvas_h: int) -> tuple[int, int, int, int]:
        """Return (left, top, width, height) in integer pixels."""
        left = int(round(self.x * canvas_w))
        top = int(round(self.y * canvas_h))
        width = max(1, int(round(self.w * canvas_w)))
        height = max(1, int(round(self.h * canvas_h)))
        return left, top, width, height


class TextStyle(BaseModel):
    """Typography settings kept live and editable in PPTX/PSD/Canva."""

    font_family: str = "Arial"
    font_size_pt: float = Field(default=14.0, gt=0.0, le=200.0)
    bold: bool = False
    italic: bool = False
    color_hex: str = "#111827"
    align: Literal["left", "center", "right"] = "left"
    valign: Literal["top", "middle", "bottom"] = "middle"
    line_spacing: float = Field(default=1.15, gt=0.5, le=3.0)
    bg_pill_hex: Optional[str] = None
    bg_pill_opacity: float = Field(default=0.90, ge=0.0, le=1.0)
    border_hex: Optional[str] = None
    role: Optional[TextRole] = None

    @field_validator("color_hex")
    @classmethod
    def validate_color(cls, v: str) -> str:
        return _check_hex(v)

    @field_validator("bg_pill_hex", "border_hex")
    @classmethod
    def validate_optional_color(cls, v: Optional[str]) -> Optional[str]:
        return _check_hex(v) if v is not None else None


class UnitVariant(BaseModel):
    """Angle-specific subunit variant for multi-angle 3D/cylindrical unit groups."""

    angle_label: Literal["front", "three_quarter", "side", "back"] = "front"
    asset_path: str
    svg_path: Optional[str] = None
    min_abs_cos: float = Field(default=0.0, ge=0.0, le=1.0)


class UnitInstance(BaseModel):
    """Explicit single unit placement inside a unit_group."""

    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    scale_x: float = Field(default=1.0, gt=0.0, le=10.0)
    scale_y: float = Field(default=1.0, gt=0.0, le=10.0)
    rotation_deg: float = 0.0
    flip_x: bool = False
    flip_y: bool = False
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    brightness: float = Field(default=1.0, gt=0.2, le=1.5)
    z_offset: float = 0.0
    variant_idx: int = 0


class UnitGroupSpec(BaseModel):
    """Declarative stamp-and-group specification for repeating scientific units."""

    mode: UnitLayoutMode = "linear"
    unit_asset_path: Optional[str] = None
    unit_svg_path: Optional[str] = None
    unit_variants: list[UnitVariant] = Field(default_factory=list)
    unit_width: float = Field(default=0.025, gt=0.001, le=0.5)   # normalized canvas width
    unit_height: float = Field(default=0.055, gt=0.001, le=0.5)  # normalized canvas height
    count: int = Field(default=10, ge=1, le=400)
    dual_leaflet: bool = False          # Mirror a second row below (phospholipid bilayer!)
    leaflet_gap: float = Field(default=0.0, ge=0.0, le=0.4)
    flip_x: bool = False
    flip_y: bool = False
    rotation_offset_deg: float = 0.0
    gap_ranges: list[tuple[float, float]] = Field(default_factory=list)  # Skip x or t in [a, b]
    # Curve (quadratic/cubic Bezier control points in normalized [0, 1] canvas coords)
    bezier_points: list[tuple[float, float]] = Field(default_factory=list)
    # Radial / pseudo_3d_ring params
    center: Optional[tuple[float, float]] = None
    radius_x: float = Field(default=0.12, gt=0.005, le=0.5)
    radius_y: float = Field(default=0.04, gt=0.001, le=0.5)
    start_deg: float = 0.0
    end_deg: float = 360.0
    shade_depth: float = Field(default=0.28, ge=0.0, le=0.7)  # Darkens side/back subunits
    min_scale_x: float = Field(default=0.35, gt=0.05, le=1.0)
    arc_filter: Literal["all", "back", "front"] = "all"
    alternate_variants: bool = False
    # Explicit placements
    instances: list[UnitInstance] = Field(default_factory=list)


class Render3DSpec(BaseModel):
    """Specification for local headless PyMOL 3D subunit rendering."""

    engine: Literal["pymol"] = "pymol"
    script_path: Optional[str] = None
    pdb_id: Optional[str] = None
    pdb_path: Optional[str] = None
    selection: str = "all"
    representation: Literal["surface", "cartoon", "spheres", "sticks", "cgo"] = "surface"
    color_hex: Optional[str] = None
    view_matrix: Optional[list[float]] = None
    ray_width: int = Field(default=1920, ge=128, le=8192)
    ray_height: Optional[int] = Field(default=None, ge=128, le=8192)
    trim_to_bbox: bool = True

    @field_validator("color_hex")
    @classmethod
    def validate_color_hex(cls, v: Optional[str]) -> Optional[str]:
        return _check_hex(v) if v is not None else None

    @field_validator("view_matrix")
    @classmethod
    def validate_view_matrix(cls, v: Optional[list[float]]) -> Optional[list[float]]:
        if v is None:
            return None
        if len(v) != 18:
            raise ValueError(f"view_matrix must contain exactly 18 floats (got {len(v)}).")
        return v


class JournalProfile(BaseModel):
    """Target journal / publication style guidelines applied to a job."""

    name: str
    key: str = "custom"
    width_1col_in: Optional[float] = None
    width_2col_in: Optional[float] = None
    min_font_pt: float = Field(default=6.0, gt=0.0, le=72.0)
    recommended_font: str = "Arial"
    min_dpi: int = Field(default=300, ge=72, le=1200)
    colorblind_safe: bool = True
    url: Optional[str] = None
    source_note: str = ""
    researched: bool = False


class MoleculeSpec(BaseModel):
    """RDKit scientifically accurate 2D/3D small-molecule specification."""

    smiles: Optional[str] = None
    name: Optional[str] = None
    dim: Literal["2d", "3d"] = "2d"
    preserve_cpk: bool = True
    bond_line_width: float = Field(default=2.6, gt=0.5, le=10.0)


class AssetRef(BaseModel):
    """Provenance & license metadata for open-source library assets (CREDITS.md)."""

    asset_id: Optional[str] = None
    source: str
    license: str = "CC0"
    attribution: str = ""
    source_url: str = ""


class SoulTarget(BaseModel):
    """High-impact scientific invariant that must survive every polish pass."""

    id: str = Field(min_length=1)
    claim: str = Field(min_length=1)
    layer_ids: list[str] = Field(default_factory=list)
    must_preserve: list[str] = Field(default_factory=list)
    verification_note: str = ""


class ScientificAuditFlag(BaseModel):
    """Factual inaccuracy or ambiguity spotted in the input prompt/image."""

    id: str = Field(min_length=1)
    severity: Literal["error", "warning", "ambiguity"] = "warning"
    description: str = Field(min_length=1)
    proposed_correction: str = ""
    status: Literal["open", "corrected", "kept_as_hypothesis", "overridden"] = "open"


class ScientificContract(BaseModel):
    """Domain-agnostic scientific storytelling, integrity & accessibility contract."""

    story_flow: str = ""
    reading_path: Literal["left_to_right", "top_to_bottom", "radial", "dual_panel_compare", "cycle"] = "left_to_right"
    soul_targets: list[SoulTarget] = Field(default_factory=list)
    audit_flags: list[ScientificAuditFlag] = Field(default_factory=list)
    redundant_encoding_verified: bool = False


class LayerSpec(BaseModel):
    """Single layer specification in the ordered illustration stack."""

    id: str = Field(min_length=1, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$")
    name: str = Field(min_length=1)
    group: str = "Structures"
    z_index: int
    kind: LayerKind
    bbox: BBox
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    visible: bool = True
    generator: GeneratorType = "code"

    # Layer-kind inputs
    prompt: Optional[str] = None
    script_path: Optional[str] = None
    svg_path: Optional[str] = None
    raw_asset_path: Optional[str] = None
    chroma_hex: Optional[str] = None
    text: Optional[str] = None
    text_style: Optional[TextStyle] = None

    # Native PPTX geometric shape properties (vector_shape)
    shape_type: Optional[ShapeType] = None
    shape_fill_hex: Optional[str] = None
    shape_gradient_end_hex: Optional[str] = None
    shape_gradient_angle: float = 90.0
    shape_stroke_hex: Optional[str] = None
    shape_stroke_pt: float = Field(default=1.5, ge=0.0, le=20.0)
    shape_radius: float = Field(default=0.15, ge=0.0, le=0.5)

    # Visual depth (soft drop shadow in compositor & OOXML PPTX)
    shadow: bool = False
    shadow_opacity: float = Field(default=0.22, ge=0.0, le=1.0)
    shadow_blur_pt: float = Field(default=6.0, ge=0.0, le=30.0)
    shadow_offset_pt: float = Field(default=2.5, ge=0.0, le=20.0)

    # Reusable unit stamp-and-group spec (unit_group)
    unit_spec: Optional[UnitGroupSpec] = None

    # Local PyMOL 3D render spec (render_3d)
    render_3d: Optional[Render3DSpec] = None

    # RDKit molecule spec (molecule)
    molecule: Optional[MoleculeSpec] = None

    # Open-source asset provenance / licensing
    asset_ref: Optional[AssetRef] = None

    # Leader line coordinates (normalized 0.0-1.0)
    leader_from: Optional[tuple[float, float]] = None
    leader_to: Optional[tuple[float, float]] = None
    leader_control: Optional[tuple[float, float]] = None
    leader_style: LeaderStyle = "straight"
    leader_color_hex: str = "#1F2937"
    leader_width_pt: float = Field(default=1.5, gt=0.0, le=20.0)
    leader_arrow: LeaderArrow = "end"
    leader_dashed: bool = False

    # Populated after generation / cleanup
    asset_path: Optional[str] = None
    status: LayerStatus = "pending"
    notes: Optional[str] = None

    @field_validator("leader_color_hex")
    @classmethod
    def validate_leader_color(cls, v: str) -> str:
        return _check_hex(v)

    @field_validator("chroma_hex", "shape_fill_hex", "shape_gradient_end_hex", "shape_stroke_hex")
    @classmethod
    def validate_optional_hex(cls, v: Optional[str]) -> Optional[str]:
        return _check_hex(v) if v is not None else None

    @field_validator("leader_from", "leader_to", "leader_control")
    @classmethod
    def validate_point(cls, v: Optional[tuple[float, float]]) -> Optional[tuple[float, float]]:
        if v is None:
            return None
        px, py = v
        if not (0.0 <= px <= 1.0 and 0.0 <= py <= 1.0):
            raise ValueError(f"Leader point {v} must stay inside normalized [0.0, 1.0].")
        return v

    @model_validator(mode="after")
    def validate_kind_fields(self) -> "LayerSpec":
        if self.kind == "text_label" and not self.text:
            raise ValueError(f"Layer '{self.id}' (text_label) requires non-empty 'text'.")
        if self.kind == "callout_leader" and (self.leader_from is None or self.leader_to is None):
            raise ValueError(
                f"Layer '{self.id}' (callout_leader) requires 'leader_from' and 'leader_to'."
            )
        if self.kind == "vector_shape" and not self.shape_type:
            raise ValueError(f"Layer '{self.id}' (vector_shape) requires 'shape_type'.")
        if self.kind == "unit_group" and self.unit_spec is None:
            raise ValueError(f"Layer '{self.id}' (unit_group) requires 'unit_spec'.")
        if self.kind == "molecule" and self.molecule is None:
            raise ValueError(f"Layer '{self.id}' (molecule) requires 'molecule'.")
        return self


class StyleGuide(BaseModel):
    """Shared visual contract inherited by all layers in a job."""

    preset: str = "biorender_clean"
    aesthetic: str = (
        "Clean modern scientific editorial illustration (BioRender-style), "
        "smooth subtle shading, crisp balanced silhouettes, high readability"
    )
    palette_hex: list[str] = Field(
        default_factory=lambda: [
            "#FFFFFF",
            "#0F4C81",
            "#2A9D8F",
            "#E9C46A",
            "#E76F51",
            "#6D597A",
            "#1F2937",
        ]
    )
    stroke_color_hex: str = "#1F2937"
    lighting: str = "soft uniform top-left directional lighting"
    default_font: str = "Arial"
    bg_color_hex: str = "#FFFFFF"
    visual_mode: Literal["high_contrast_abstract", "flat_print"] = "high_contrast_abstract"
    neutral_palette_hex: list[str] = Field(default_factory=list)

    @field_validator("stroke_color_hex", "bg_color_hex")
    @classmethod
    def validate_style_hex(cls, v: str) -> str:
        return _check_hex(v)

    @field_validator("palette_hex")
    @classmethod
    def validate_palette(cls, values: list[str]) -> list[str]:
        return [_check_hex(v) for v in values]


class IllustrationManifest(BaseModel):
    """Top-level manifest stored at jobs/<job_id>/manifest.json."""

    job_id: str = Field(min_length=1, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$")
    title: str
    canvas_preset: Optional[str] = None
    width_in: float = Field(default=13.333, gt=0.5, le=100.0)
    height_in: float = Field(default=7.5, gt=0.5, le=100.0)
    dpi: int = Field(default=300, ge=72, le=600)
    mode: Literal["from_prompt", "decompose_cloud", "decompose_hybrid"] = "from_prompt"
    source_prompt: Optional[str] = None
    source_image: Optional[str] = None
    journal_profile: Optional[JournalProfile] = None
    scientific_contract: Optional[ScientificContract] = None
    style: StyleGuide = Field(default_factory=StyleGuide)
    layers: list[LayerSpec] = Field(default_factory=list)

    @property
    def canvas_px(self) -> tuple[int, int]:
        """Canvas pixel size scaled to a reasonable working resolution (preview/PSD)."""
        scale_dpi = min(self.dpi, 200)
        return int(round(self.width_in * scale_dpi)), int(round(self.height_in * scale_dpi))

    @property
    def ordered_layers(self) -> list[LayerSpec]:
        """Layers sorted strictly bottom-to-top by z_index."""
        return sorted(self.layers, key=lambda layer: (layer.z_index, layer.id))

    def get_layer(self, layer_id: str) -> LayerSpec:
        for layer in self.layers:
            if layer.id == layer_id:
                return layer
        raise KeyError(f"Layer '{layer_id}' not found in job '{self.job_id}'.")

    @model_validator(mode="after")
    def validate_unique_ids(self) -> "IllustrationManifest":
        ids = [layer.id for layer in self.layers]
        if len(ids) != len(set(ids)):
            dupes = sorted({x for x in ids if ids.count(x) > 1})
            raise ValueError(f"Duplicate layer IDs found: {dupes}")
        return self
