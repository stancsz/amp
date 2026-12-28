"""Pinned Dory2 physical offload count for the research runtime.

The pinned fork's Dory2 n_layer_physical() returns pattern.size(). Its loader
requires that size to equal input + recurrent + output and the GGUF block
count. llama-model.cpp reports the physical count plus one output layer.
"""
import importlib.util
from pathlib import Path
import re

GPU_LAYERS = 53
KEYS = {"dory2.block_count", "dory2.input_layer_count", "dory2.recurrent_layer_count",
        "dory2.output_layer_count", "dory2.num_loops"}


def model_layers(path):
    # Caller verifies the pinned model digest before using this metadata.
    parser_path = (Path(__file__).resolve().parents[1] / "2026-12-25-dory-provenance-correction" / "dory_guard.py")
    spec = importlib.util.spec_from_file_location("ablation_gguf_metadata", parser_path)
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    parser.KEYS = KEYS
    fields = parser.metadata(Path(path))
    counts = [fields.get("dory2." + k) for k in
              ("input_layer_count", "recurrent_layer_count", "output_layer_count")]
    if (any(type(n) is not int or n <= 0 for n in counts)
            or fields.get("dory2.num_loops") != 4
            or sum(counts) != fields.get("dory2.block_count") or sum(counts) + 1 != GPU_LAYERS):
        raise ValueError("unexpected Dory2 physical layer metadata")
    return GPU_LAYERS


def full_offload(text):
    counts = re.findall(r"offloaded\s+(\d+)/(\d+)\s+layers to GPU", text, re.I)
    return bool(counts) and all((int(a), int(b)) == (GPU_LAYERS, GPU_LAYERS) for a, b in counts)
