"""
Style utilities for applying colors, fonts, and styling to poster content.

This module handles style application including colors, fonts, symbols,
and other visual styling options.

Also includes overflow protection features:
- Dynamic text height calculation
- Element spacing protection
- Auto font scaling for content-heavy sections
"""

import os
from typing import List, Dict, Any, Optional, Tuple
from utils.wei_utils import style_bullet_content


# ============================================================================
# Overflow Protection Constants
# ============================================================================

# Minimum margin between elements (in inches)
MIN_MARGIN = 0.1

# Minimum padding inside text boxes (in inches)
MIN_PADDING = 0.05

# Minimum text box height (in inches)
MIN_TEXTBOX_HEIGHT = 0.3

# Font size reduction step (in points)
FONT_REDUCTION_STEP = 2

# Minimum font size (in points)
MIN_FONT_SIZE = 8

# Maximum content ratio (content should not exceed this ratio of container)
MAX_CONTENT_RATIO = 0.95


# ============================================================================
# Overflow Protection Functions
# ============================================================================

def calculate_min_textbox_height(
    text_content: str,
    width_inch: float,
    font_size_pt: int = 18,
    line_spacing: float = 1.2,
    padding_inch: float = 0.1
) -> float:
    """
    Calculate the minimum height required for text content.
    
    Args:
        text_content: The text to fit in the textbox
        width_inch: Width of the textbox in inches
        font_size_pt: Font size in points
        line_spacing: Line spacing multiplier
        padding_inch: Internal padding in inches
        
    Returns:
        Minimum required height in inches
    """
    if not text_content:
        return MIN_TEXTBOX_HEIGHT
    
    # Characters per line estimate (roughly 10 chars per inch at 18pt)
    chars_per_line = max(1, int(width_inch * 10 * (18 / font_size_pt)))
    
    if chars_per_line <= 0:
        return MIN_TEXTBOX_HEIGHT
    
    # Count lines
    words = text_content.replace('\n', ' ').split()
    lines = 0
    current_line_len = 0
    
    for word in words:
        word_len = len(word)
        if current_line_len + word_len + 1 <= chars_per_line:
            current_line_len += word_len + 1
        else:
            lines += 1
            current_line_len = word_len
    
    if current_line_len > 0:
        lines += 1
    
    if lines == 0:
        lines = 1
    
    # Height calculation
    # 1pt = 1/72 inch, at 96 DPI: 1pt = 96/72 px = 4/3 px
    line_height_inch = (font_size_pt / 72) * line_spacing
    total_height = (lines * line_height_inch) + (2 * padding_inch)
    
    return max(MIN_TEXTBOX_HEIGHT, total_height)


def check_text_overflow(
    text_content: str,
    box_width: float,
    box_height: float,
    font_size_pt: int = 18,
    line_spacing: float = 1.2
) -> bool:
    """
    Check if text content will overflow the given box dimensions.
    
    Args:
        text_content: The text to check
        box_width: Width of the textbox in inches
        box_height: Height of the textbox in inches
        font_size_pt: Font size in points
        line_spacing: Line spacing multiplier
        
    Returns:
        True if text would overflow, False otherwise
    """
    required_height = calculate_min_textbox_height(
        text_content, box_width, font_size_pt, line_spacing
    )
    return required_height > box_height


def calculate_font_scale_factor(
    text_content: str,
    box_width: float,
    box_height: float,
    current_font_size: int = 18
) -> float:
    """
    Calculate the font size scale factor to fit content in box.
    
    Args:
        text_content: The text to fit
        box_width: Width of the textbox in inches
        box_height: Height of the textbox in inches
        current_font_size: Current font size in points
        
    Returns:
        Scale factor (1.0 = no change, < 1.0 = reduce size)
    """
    if not text_content:
        return 1.0
    
    # Binary search for optimal font size
    low = MIN_FONT_SIZE
    high = current_font_size
    best_scale = 1.0
    
    for _ in range(10):  # Max iterations
        mid = (low + high) / 2
        required_height = calculate_min_textbox_height(
            text_content, box_width, mid
        )
        
        if required_height <= box_height:
            # Fits, try larger
            best_scale = mid / current_font_size
            low = mid
        else:
            # Too tall, try smaller
            high = mid
    
    return max(MIN_FONT_SIZE / current_font_size, best_scale)


def apply_smart_scaling(
    bullet_content: List[Dict],
    outline: Dict[str, Any],
    default_font_size: int = 60
) -> List[Dict]:
    """
    Apply smart font scaling to prevent overflow in content-heavy sections.
    
    This function analyzes each section's content and reduces font size
    proportionally if content would overflow the available space.
    
    Args:
        bullet_content: Bullet point content list
        outline: Poster outline with layout information
        default_font_size: Default font size for main text
        
    Returns:
        Modified bullet content with scaled font sizes
    """
    for i in range(1, len(bullet_content)):
        section = bullet_content[i]
        if not isinstance(section, dict):
            continue
        
        # Get section name from content
        section_name = None
        title_text = ""
        
        # Try to get section name from title
        title_block = section.get('title')
        if isinstance(title_block, list) and len(title_block) > 0:
            title_para = title_block[0]
            if isinstance(title_para, dict) and 'runs' in title_para:
                for run in title_para['runs']:
                    if isinstance(run, dict) and 'text' in run:
                        title_text = run['text']
                        break
        
        # Get textboxes content for analysis
        combined_text = ""
        for key in ('textbox1', 'textbox2'):
            paras = section.get(key)
            if isinstance(paras, list):
                for para in paras:
                    if isinstance(para, dict) and 'runs' in para:
                        for run in para['runs']:
                            if isinstance(run, dict) and 'text' in run:
                                combined_text += run['text'] + " "
        
        # Estimate box dimensions (if available from outline)
        box_width = 10.0  # Default width
        box_height = 5.0  # Default height
        
        if section_name and section_name in outline:
            loc = outline[section_name].get('location', {})
            if isinstance(loc, dict):
                box_width = loc.get('width', 10.0)
                box_height = loc.get('height', 5.0)
        
        # Check for overflow and calculate scale factor
        if combined_text:
            scale = calculate_font_scale_factor(
                combined_text,
                box_width,
                box_height,
                default_font_size
            )
            
            # Only reduce font size if significantly needed (> 10% reduction)
            if scale < 0.9:
                new_size = int(default_font_size * scale)
                new_size = max(MIN_FONT_SIZE, new_size)
                
                # Apply to textboxes
                for key in ('textbox1', 'textbox2'):
                    paras = section.get(key)
                    if isinstance(paras, list):
                        for para in paras:
                            if isinstance(para, dict):
                                para['font_size'] = new_size
    
    return bullet_content


def add_element_spacing(
    element: Dict[str, Any],
    margin_top: float = None,
    margin_right: float = None,
    margin_bottom: float = None,
    margin_left: float = None
) -> Dict[str, Any]:
    """
    Add margin/spacing to an element.
    
    Args:
        element: Element dictionary with location info
        margin_top: Top margin in inches
        margin_right: Right margin in inches
        margin_bottom: Bottom margin in inches
        margin_left: Left margin in inches
        
    Returns:
        Modified element with spacing applied
    """
    if 'spacing' not in element:
        element['spacing'] = {}
    
    if margin_top is not None:
        element['spacing']['top'] = max(MIN_MARGIN, margin_top)
    if margin_right is not None:
        element['spacing']['right'] = max(MIN_MARGIN, margin_right)
    if margin_bottom is not None:
        element['spacing']['bottom'] = max(MIN_MARGIN, margin_bottom)
    if margin_left is not None:
        element['spacing']['left'] = max(MIN_MARGIN, margin_left)
    
    return element


def validate_layout_no_overlap(
    elements: List[Dict[str, Any]],
    container_width: float,
    container_height: float,
    min_spacing: float = MIN_MARGIN
) -> List[Dict[str, Any]]:
    """
    Validate that elements don't overlap and adjust if necessary.
    
    Args:
        elements: List of element dictionaries with 'location' keys
        container_width: Width of the container
        container_height: Height of the container
        min_spacing: Minimum spacing between elements
        
    Returns:
        List of validated/adjusted elements
    """
    if not elements:
        return elements
    
    # Sort by vertical position (top to bottom)
    sorted_elements = sorted(
        elements,
        key=lambda e: e.get('location', {}).get('top', 0)
    )
    
    # Check and adjust vertical positions
    adjusted = []
    for elem in sorted_elements:
        elem_copy = elem.copy()
        loc = elem_copy.get('location', {})
        
        if isinstance(loc, dict):
            elem_top = loc.get('top', 0)
            elem_height = loc.get('height', 0)
            elem_bottom = elem_top + elem_height
            
            # Check against previous element
            if adjusted:
                prev = adjusted[-1]
                prev_loc = prev.get('location', {})
                prev_top = prev_loc.get('top', 0)
                prev_height = prev_loc.get('height', 0)
                prev_bottom = prev_top + prev_height
                
                # If overlap detected, adjust position
                if elem_top < prev_bottom + min_spacing:
                    loc['top'] = prev_bottom + min_spacing
                    
                    # Check if still fits in container
                    new_bottom = loc['top'] + elem_height
                    if new_bottom > container_height:
                        # Need to reduce height
                        loc['height'] = container_height - loc['top'] - min_spacing
                        loc['height'] = max(MIN_TEXTBOX_HEIGHT, loc['height'])
            
            elem_copy['location'] = loc
        adjusted.append(elem_copy)
    
    return adjusted


def calculate_safe_textbox_height(
    text_length: int,
    box_width: float,
    container_height: float,
    font_size: int = 60,
    reserved_ratio: float = 0.1
) -> float:
    """
    Calculate a safe textbox height that leaves room for other elements.
    
    Args:
        text_length: Character count of the text
        box_width: Width of the textbox in inches
        container_height: Total height of the container section
        font_size: Font size in points
        reserved_ratio: Ratio of height to reserve for other elements
        
    Returns:
        Safe height for the textbox in inches
    """
    # Base calculation from text
    base_height = calculate_min_textbox_height(
        "x" * min(text_length, 1000),  # Cap for performance
        box_width,
        font_size
    )
    
    # Reserve space for title and other elements
    available_height = container_height * (1 - reserved_ratio)
    
    # Return the lesser of calculated and available
    safe_height = min(base_height * 1.2, available_height)
    
    return max(MIN_TEXTBOX_HEIGHT, safe_height)


def apply_main_text_font_size_override(bullet_content: List[Dict], font_size_val: Any) -> List[Dict]:
    """
    Apply font size override to main text (not titles).

    Args:
        bullet_content: Bullet point content list
        font_size_val: Font size value to apply

    Returns:
        Modified bullet content
    """
    if font_size_val is None:
        return bullet_content

    try:
        fs_int = int(font_size_val)
    except Exception:
        print(f"Warning: invalid main_text_font_size '{font_size_val}', skipping override")
        return bullet_content

    # Sections: index 0 is global title area; indexes >=1 are poster sections
    for si in range(1, len(bullet_content)):
        sect = bullet_content[si]
        if not isinstance(sect, dict):
            continue
        # Only apply to main text boxes, not titles
        for key in ('textbox1', 'textbox2'):
            paras = sect.get(key)
            if isinstance(paras, list):
                for para in paras:
                    if isinstance(para, dict):
                        # Set/override paragraph-level default font size
                        para['font_size'] = fs_int

    return bullet_content


def apply_section_title_symbol(bullet_content: List[Dict], symbol: str) -> List[Dict]:
    """
    Add a prefix symbol to each section title (except global poster title).

    Args:
        bullet_content: Bullet point content list
        symbol: Symbol to prefix (e.g., '▶ ', '• ')

    Returns:
        Modified bullet content
    """
    if not symbol:
        return bullet_content

    try:
        # Skip index 0 (global title/author area)
        for i in range(1, len(bullet_content)):
            curr_content = bullet_content[i]
            title_paras = curr_content.get('title')
            if not title_paras or not isinstance(title_paras, list):
                continue

            # Only prefix on the first paragraph's first run
            first_para = title_paras[0]
            runs = first_para.get('runs') if isinstance(first_para, dict) else None
            if runs and isinstance(runs, list) and len(runs) > 0 and isinstance(runs[0], dict):
                text = runs[0].get('text', '')
                if not str(text).startswith(symbol):
                    runs[0]['text'] = f"{symbol}{text}"
    except Exception as e:
        # Non-fatal: continue without symbol if structure differs
        print(f"Warning: failed to apply section title symbol: {e}")

    return bullet_content


def apply_title_colors(
    bullet_content: List[Dict],
    title_text_color: Optional[Tuple[int, int, int]],
    title_fill_color: Optional[Tuple[int, int, int]]
) -> List[Dict]:
    """
    Apply colors to all titles (global title/author area and section titles).

    Args:
        bullet_content: Bullet point content list
        title_text_color: RGB tuple for title text
        title_fill_color: RGB tuple for title background

    Returns:
        Modified bullet content
    """
    # Apply to global title/author area (index 0)
    for k, v in bullet_content[0].items():
        style_bullet_content(v, title_text_color, title_fill_color)

    # Apply to section titles (indexes >= 1)
    for i in range(1, len(bullet_content)):
        curr_content = bullet_content[i]
        if not isinstance(curr_content, dict):
            continue
        title_block = curr_content.get('title')
        if isinstance(title_block, list):
            style_bullet_content(title_block, title_text_color, title_fill_color)

    return bullet_content


def apply_main_text_colors(
    bullet_content: List[Dict],
    main_text_color: Optional[Tuple[int, int, int]],
    main_text_fill_color: Optional[Tuple[int, int, int]]
) -> List[Dict]:
    """
    Apply colors to main text (bullet points, not titles).

    Args:
        bullet_content: Bullet point content list
        main_text_color: RGB tuple for main text
        main_text_fill_color: RGB tuple for main text background

    Returns:
        Modified bullet content
    """
    if main_text_color is None and main_text_fill_color is None:
        return bullet_content

    # Skip index 0 (global title/author area)
    for i in range(1, len(bullet_content)):
        curr_content = bullet_content[i]
        if not isinstance(curr_content, dict):
            continue
        # Apply to bullet point textboxes
        for key in ('textbox1', 'textbox2'):
            if key in curr_content:
                text_color = main_text_color if main_text_color is not None else (0, 0, 0)
                fill_color = main_text_fill_color if main_text_fill_color is not None else (255, 255, 255)
                style_bullet_content(curr_content[key], text_color, fill_color)

    return bullet_content


def apply_all_styles(
    bullet_content: List[Dict],
    title_text_color: Optional[Tuple[int, int, int]],
    title_fill_color: Optional[Tuple[int, int, int]],
    main_text_color: Optional[Tuple[int, int, int]],
    main_text_fill_color: Optional[Tuple[int, int, int]],
    section_title_symbol: str = '',
    main_text_font_size: Any = None
) -> List[Dict]:
    """
    Apply all style configurations to bullet content.

    This is a convenience function that applies all styling in the correct order.

    Args:
        bullet_content: Bullet point content list
        title_text_color: RGB tuple for title text
        title_fill_color: RGB tuple for title background
        main_text_color: RGB tuple for main text
        main_text_fill_color: RGB tuple for main text background
        section_title_symbol: Symbol to prefix to section titles
        main_text_font_size: Font size for main text

    Returns:
        Fully styled bullet content
    """
    # Apply font size override first
    bullet_content = apply_main_text_font_size_override(bullet_content, main_text_font_size)

    # Apply section title symbol
    bullet_content = apply_section_title_symbol(bullet_content, section_title_symbol)

    # Apply title colors
    bullet_content = apply_title_colors(bullet_content, title_text_color, title_fill_color)

    # Apply main text colors
    bullet_content = apply_main_text_colors(bullet_content, main_text_color, main_text_fill_color)

    return bullet_content
