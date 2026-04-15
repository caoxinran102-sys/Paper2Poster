#!/usr/bin/env python3
"""Test script to verify Paper2Poster modifications."""
import os
import sys

# Add project to path
project_root = '/home/victoria/Paper2Poster'
sys.path.insert(0, project_root)

print("=" * 60)
print("Testing Paper2Poster Modifications (WSL)")
print("=" * 60)

# Test 1: Workspace configuration
print("\n[Test 1] Workspace Configuration")
print("-" * 40)
try:
    from utils.config_utils import get_workspace_dir, get_output_dir
    workspace = get_workspace_dir()
    print(f"✓ Workspace directory: {workspace}")
    print(f"✓ Workspace exists: {os.path.exists(workspace)}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 2: Check HTML module
print("\n[Test 2] HTML Conversion Module")
print("-" * 40)
try:
    from utils.pptx_to_html import convert_pptx_to_html
    print("✓ pptx_to_html module imported successfully")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 3: Check overflow protection
print("\n[Test 3] Overflow Protection")
print("-" * 40)
try:
    from utils.style_utils import calculate_min_textbox_height, MIN_MARGIN
    height = calculate_min_textbox_height("Test content", 10.0, 18)
    print(f"✓ calculate_min_textbox_height: {height:.3f} inches")
    print(f"✓ MIN_MARGIN: {MIN_MARGIN}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 4: Check layout functions
print("\n[Test 4] Layout Functions")
print("-" * 40)
try:
    from PosterAgent.gen_outline_layout import validate_bounding_boxes, MIN_MARGIN
    test_boxes = {
        'box1': {'left': 0, 'top': 0, 'width': 5, 'height': 5},
        'box2': {'left': 6, 'top': 6, 'width': 4, 'height': 4}
    }
    issues = validate_bounding_boxes(test_boxes, 12, 12, MIN_MARGIN)
    print(f"✓ validate_bounding_boxes: {len(issues)} issues")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 5: Check files
print("\n[Test 5] Modified Files")
print("-" * 40)
files = [
    '/home/victoria/Paper2Poster/utils/pptx_to_html.py',
    '/home/victoria/Paper2Poster/utils/config_utils.py',
    '/home/victoria/Paper2Poster/utils/style_utils.py',
    '/home/victoria/Paper2Poster/PosterAgent/gen_outline_layout.py',
    '/home/victoria/Paper2Poster/PosterAgent/new_pipeline.py',
]
for f in files:
    exists = os.path.exists(f)
    print(f"{'✓' if exists else '✗'} {os.path.basename(f)}")

print("\n" + "=" * 60)
print("Test Complete!")
print("=" * 60)
