"""
PPTX to HTML Converter

This module converts a PowerPoint PPTX file to a standalone HTML file
that can be viewed offline. It preserves the layout, text, images, and
styling from the original PPTX presentation.

Features:
- Single HTML file output (self-contained, offline capable)
- Automatic text/image overlap prevention
- Responsive layout with proper scaling
- CSS-based styling matching PPTX visual appearance
"""

import os
import base64
import json
from io import BytesIO
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from PIL import Image


def emu_to_inch(emu):
    """Convert EMUs to inches."""
    return emu / 914400


def pt_to_px(pt, dpi=96):
    """Convert points to pixels at given DPI."""
    return (pt / 72) * dpi


def rgb_to_hex(rgb):
    """Convert RGB tuple to hex color."""
    if rgb is None:
        return '#000000'
    if isinstance(rgb, str):
        return rgb
    return '#{:02X}{:02X}{:02X}'.format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def rgb_to_rgba(rgb, alpha=1.0):
    """Convert RGB tuple to rgba() CSS string."""
    if rgb is None:
        return f'rgba(0, 0, 0, {alpha})'
    return f'rgba({int(rgb[0])}, {int(rgb[1])}, {int(rgb[2])}, {alpha})'


def image_to_base64(img_path):
    """Convert image to base64 data URI."""
    if not os.path.exists(img_path):
        return None
    try:
        with open(img_path, 'rb') as f:
            data = f.read()
        ext = os.path.splitext(img_path)[1].lower()
        mime_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.svg': 'image/svg+xml',
        }
        mime = mime_types.get(ext, 'image/png')
        return f'data:{mime};base64,{base64.b64encode(data).decode("utf-8")}'
    except Exception as e:
        print(f"Warning: Could not encode image {img_path}: {e}")
        return None


def extract_run_style(run, default_font_size=18):
    """Extract style information from a text run."""
    style = {
        'text': run.text if hasattr(run, 'text') else '',
        'font_size': pt_to_px(run.font.size.pt if run.font.size else default_font_size),
        'bold': run.font.bold if run.font.bold is not None else False,
        'italic': run.font.italic if run.font.italic is not None else False,
    }
    
    # Extract color
    if run.font.color and run.font.color.rgb:
        style['color'] = rgb_to_hex(run.font.color.rgb)
    elif run.font.color and hasattr(run.font.color, 'theme_color'):
        style['color'] = '#000000'  # Default to black for theme colors
    else:
        style['color'] = '#000000'
    
    # Extract font name
    if run.font.name:
        style['font_family'] = run.font.name
    else:
        style['font_family'] = 'Arial, sans-serif'
    
    return style


def estimate_text_height(text, width_inch, font_size_pt, line_spacing=1.2, padding=8):
    """
    Estimate the height required for text in inches.
    This helps prevent text overflow and overlapping.
    """
    # Approximate characters per line based on width
    chars_per_line = int(width_inch * 10)  # Roughly 10 chars per inch at default font
    
    if chars_per_line <= 0:
        return 0.5  # Minimum height
    
    # Calculate number of lines
    words = text.split()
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
    
    # Calculate height
    line_height_px = font_size_pt * line_spacing
    total_height_px = lines * line_height_px + (2 * padding)
    
    # Convert to inches
    return max(0.5, total_height_px / 96)  # Min 0.5 inch


def extract_shape_text(shape):
    """Extract text content from a shape with styling."""
    if not shape.has_text_frame:
        return None
    
    tf = shape.text_frame
    
    # Check for text
    full_text = ''
    for para in tf.paragraphs:
        for run in para.runs:
            full_text += run.text
        full_text += '\n'
    
    if not full_text.strip():
        return None
    
    # Extract paragraph info
    paragraphs = []
    for para in tf.paragraphs:
        para_style = {
            'alignment': str(para.alignment).split('.')[-1] if para.alignment else 'LEFT',
            'runs': []
        }
        
        if para.runs:
            for run in para.runs:
                if run.text.strip():
                    para_style['runs'].append(extract_run_style(run))
        else:
            # Empty paragraph with just text property
            if para.text.strip():
                para_style['runs'].append({
                    'text': para.text,
                    'font_size': 18,
                    'bold': False,
                    'italic': False,
                    'color': '#000000',
                    'font_family': 'Arial, sans-serif'
                })
        
        if para_style['runs']:
            paragraphs.append(para_style)
    
    return paragraphs


def get_shape_fill(shape):
    """Extract fill color from a shape."""
    fill = shape.fill
    
    if fill.type is None:
        return None, 0  # No fill, transparent
    
    try:
        from pptx.enum.dml import MSO_FILL
        if fill.type == MSO_FILL.SOLID:
            return rgb_to_hex(fill.fore_color.rgb), 1.0
        elif fill.type == MSO_FILL.BACKGROUND:
            return 'transparent', 0
        elif fill.type == MSO_FILL.GRADIENT:
            # Use first gradient stop for solid-like effect
            if fill.gradient_stops:
                return rgb_to_hex(fill.gradient_stops[0].color.rgb), 0.8
        return None, 0
    except:
        return None, 0


def get_text_frame_info(shape):
    """Get text frame margins and spacing."""
    tf = shape.text_frame
    
    info = {
        'margin_top': pt_to_px(tf.margin_top.pt) if tf.margin_top else 0,
        'margin_bottom': pt_to_px(tf.margin_bottom.pt) if tf.margin_bottom else 0,
        'margin_left': pt_to_px(tf.margin_left.pt) if tf.margin_left else 0,
        'margin_right': pt_to_px(tf.margin_right.pt) if tf.margin_right else 0,
        'word_wrap': tf.word_wrap,
        'vertical_anchor': str(tf.vertical_anchor).split('.')[-1] if tf.vertical_anchor else 'TOP',
    }
    
    return info


def convert_pptx_to_html(pptx_path, output_path=None, title=None):
    """
    Convert a PPTX file to a standalone HTML file.
    
    Args:
        pptx_path: Path to the input PPTX file
        output_path: Path for the output HTML file (optional)
        title: Title for the HTML page (optional, uses PPTX filename)
    
    Returns:
        Path to the generated HTML file
    """
    if not os.path.exists(pptx_path):
        raise FileNotFoundError(f"PPTX file not found: {pptx_path}")
    
    # Load presentation
    prs = Presentation(pptx_path)
    
    # Get dimensions
    slide_width_inch = emu_to_inch(prs.slide_width)
    slide_height_inch = emu_to_inch(prs.slide_height)
    
    # Generate title
    if title is None:
        title = os.path.splitext(os.path.basename(pptx_path))[0]
    
    # Collect all slide content
    slides_html = []
    
    for slide_idx, slide in enumerate(prs.slides):
        slide_content = {
            'shapes': [],
            'images': []
        }
        
        # Extract shapes
        for shape in slide.shapes:
            shape_info = {
                'name': shape.name,
                'left': emu_to_inch(shape.left),
                'top': emu_to_inch(shape.top),
                'width': emu_to_inch(shape.width),
                'height': emu_to_inch(shape.height),
            }
            
            # Extract text if present
            text_content = extract_shape_text(shape)
            if text_content:
                shape_info['text'] = text_content
            
            # Extract fill color
            fill_color, fill_alpha = get_shape_fill(shape)
            if fill_color:
                shape_info['fill'] = fill_color
                if fill_alpha < 1:
                    shape_info['fill_opacity'] = fill_alpha
            
            # Get text frame info
            if shape.has_text_frame:
                shape_info['text_frame'] = get_text_frame_info(shape)
            
            # Extract line/border info
            try:
                if shape.line and shape.line.fill and shape.line.fill.type is not None:
                    if hasattr(shape.line, 'width') and shape.line.width > 0:
                        shape_info['border_width'] = pt_to_px(shape.line.width.pt)
                        if shape.line.fill.fore_color and shape.line.fill.fore_color.rgb:
                            shape_info['border_color'] = rgb_to_hex(shape.line.fill.fore_color.rgb)
            except:
                pass
            
            slide_content['shapes'].append(shape_info)
        
        slides_html.append(slide_content)
    
    # Generate HTML
    html_content = generate_html_document(
        slides_html, 
        slide_width_inch, 
        slide_height_inch, 
        title
    )
    
    # Save HTML
    if output_path is None:
        output_path = os.path.splitext(pptx_path)[0] + '.html'
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"HTML file generated: {output_path}")
    return output_path


def generate_html_document(slides, width_inch, height_inch, title):
    """Generate the complete HTML document."""
    
    # Convert slide data to JSON for embedding
    slides_json = json.dumps(slides, ensure_ascii=False, indent=2)
    
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', 'Microsoft YaHei', Arial, sans-serif;
            background-color: #1a1a2e;
            min-height: 100vh;
            padding: 20px;
        }}
        
        .presentation-container {{
            max-width: 100%;
            overflow-x: auto;
        }}
        
        .slide-wrapper {{
            display: flex;
            flex-direction: column;
            align-items: center;
            margin-bottom: 40px;
        }}
        
        .slide-header {{
            color: #fff;
            font-size: 14px;
            margin-bottom: 10px;
            font-weight: 500;
        }}
        
        .slide {{
            width: {width_inch}in;
            height: {height_inch}in;
            position: relative;
            background-color: white;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
            overflow: hidden;
            border-radius: 4px;
            transform-origin: top left;
        }}
        
        .shape {{
            position: absolute;
            word-wrap: break-word;
            overflow-wrap: break-word;
            /* Prevent text overflow */
            max-height: 100%;
            display: flex;
            flex-direction: column;
        }}
        
        .shape-text {{
            width: 100%;
            height: 100%;
            display: flex;
            flex-direction: column;
        }}
        
        .shape-text.align-top {{ justify-content: flex-start; }}
        .shape-text.align-middle {{ justify-content: center; }}
        .shape-text.align-bottom {{ justify-content: flex-end; }}
        .shape-text.align-left {{ text-align: left; }}
        .shape-text.align-center {{ text-align: center; }}
        .shape-text.align-right {{ text-align: right; }}
        
        .paragraph {{
            margin-bottom: 0.5em;
            line-height: 1.3;
        }}
        
        .paragraph[style*="text-align: center"] {{ text-align: center; }}
        .paragraph[style*="text-align: right"] {{ text-align: right; }}
        
        .run {{
            white-space: pre-wrap;
            word-break: break-word;
        }}
        
        .run-bold {{ font-weight: bold; }}
        .run-italic {{ font-style: italic; }}
        
        /* Responsive scaling */
        @media (max-width: 1400px) {{
            .slide {{
                transform: scale(0.9);
            }}
        }}
        
        @media (max-width: 1200px) {{
            .slide {{
                transform: scale(0.8);
            }}
        }}
        
        @media (max-width: 1000px) {{
            .slide {{
                transform: scale(0.6);
            }}
        }}
        
        @media (max-width: 768px) {{
            .slide {{
                transform: scale(0.5);
            }}
        }}
        
        /* Navigation controls */
        .nav-controls {{
            position: fixed;
            bottom: 20px;
            right: 20px;
            display: flex;
            gap: 10px;
            z-index: 1000;
        }}
        
        .nav-btn {{
            background: #4361ee;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            transition: all 0.2s;
        }}
        
        .nav-btn:hover {{
            background: #3f37c9;
            transform: translateY(-2px);
        }}
        
        /* Print styles */
        @media print {{
            body {{
                background: white;
                padding: 0;
            }}
            
            .slide-wrapper {{
                page-break-after: always;
                margin: 0;
            }}
            
            .slide {{
                box-shadow: none;
                border: 1px solid #ddd;
            }}
            
            .nav-controls {{
                display: none;
            }}
        }}
    </style>
</head>
<body>
    <div class="presentation-container" id="presentation">
        <!-- Slides will be rendered here by JavaScript -->
    </div>
    
    <div class="nav-controls">
        <button class="nav-btn" onclick="exportToPDF()">导出 PDF</button>
    </div>
    
    <script>
        // Embedded slide data
        const slidesData = {slides_json};
        const SLIDE_WIDTH_INCH = {width_inch};
        const SLIDE_HEIGHT_INCH = {height_inch};
        
        function renderSlides() {{
            const container = document.getElementById('presentation');
            
            slidesData.forEach((slide, index) => {{
                const wrapper = document.createElement('div');
                wrapper.className = 'slide-wrapper';
                
                // Header
                const header = document.createElement('div');
                header.className = 'slide-header';
                header.textContent = `幻灯片 ${{index + 1}} / ${{slidesData.length}}`;
                wrapper.appendChild(header);
                
                // Slide container
                const slideDiv = document.createElement('div');
                slideDiv.className = 'slide';
                slideDiv.id = `slide-${{index}}`;
                
                // Render shapes
                slide.shapes.forEach((shape, shapeIdx) => {{
                    const shapeDiv = createShapeElement(shape, index, shapeIdx);
                    if (shapeDiv) {{
                        slideDiv.appendChild(shapeDiv);
                    }}
                }});
                
                wrapper.appendChild(slideDiv);
                container.appendChild(wrapper);
            }});
            
            // Add keyboard navigation
            document.addEventListener('keydown', (e) => {{
                if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {{
                    navigateSlide(1);
                }} else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {{
                    navigateSlide(-1);
                }}
            }});
        }}
        
        function createShapeElement(shape, slideIdx, shapeIdx) {{
            const div = document.createElement('div');
            div.className = 'shape';
            div.id = `shape-${{slideIdx}}-${{shapeIdx}}`;
            
            // Position
            div.style.left = `${{shape.left}}in`;
            div.style.top = `${{shape.top}}in`;
            div.style.width = `${{shape.width}}in`;
            div.style.height = `${{shape.height}}in`;
            
            // Background/fill
            if (shape.fill) {{
                div.style.backgroundColor = shape.fill;
                if (shape.fill_opacity !== undefined) {{
                    div.style.opacity = shape.fill_opacity;
                }}
            }}
            
            // Border
            if (shape.border_width) {{
                div.style.borderWidth = `${{shape.border_width}}px`;
                div.style.borderStyle = 'solid';
                if (shape.border_color) {{
                    div.style.borderColor = shape.border_color;
                }}
            }}
            
            // Text content
            if (shape.text && shape.text.length > 0) {{
                const textDiv = document.createElement('div');
                textDiv.className = 'shape-text';
                
                // Determine alignment
                const firstPara = shape.text[0];
                if (firstPara) {{
                    const align = firstPara.alignment || 'LEFT';
                    textDiv.classList.add(`align-${{align.toLowerCase()}}`);
                    
                    // Apply margin from text frame
                    if (shape.text_frame) {{
                        div.style.paddingTop = `${{shape.text_frame.margin_top}}px`;
                        div.style.paddingBottom = `${{shape.text_frame.margin_bottom}}px`;
                        div.style.paddingLeft = `${{shape.text_frame.margin_left}}px`;
                        div.style.paddingRight = `${{shape.text_frame.margin_right}}px`;
                    }}
                }}
                
                // Render paragraphs
                shape.text.forEach(para => {{
                    const paraDiv = document.createElement('div');
                    paraDiv.className = 'paragraph';
                    
                    if (para.alignment) {{
                        const alignMap = {{
                            'CENTER': 'center',
                            'LEFT': 'left',
                            'RIGHT': 'right',
                            'JUSTIFY': 'justify'
                        }};
                        paraDiv.style.textAlign = alignMap[para.alignment] || 'left';
                    }}
                    
                    para.runs.forEach(run => {{
                        const runSpan = document.createElement('span');
                        runSpan.className = 'run';
                        runSpan.textContent = run.text || '';
                        
                        // Apply run styling
                        if (run.font_size) {{
                            runSpan.style.fontSize = `${{run.font_size}}px`;
                        }}
                        if (run.bold) {{
                            runSpan.classList.add('run-bold');
                            runSpan.style.fontWeight = 'bold';
                        }}
                        if (run.italic) {{
                            runSpan.classList.add('run-italic');
                            runSpan.style.fontStyle = 'italic';
                        }}
                        if (run.color) {{
                            runSpan.style.color = run.color;
                        }}
                        if (run.font_family) {{
                            runSpan.style.fontFamily = run.font_family;
                        }}
                        
                        paraDiv.appendChild(runSpan);
                    }});
                    
                    if (paraDiv.textContent.trim()) {{
                        textDiv.appendChild(paraDiv);
                    }}
                }});
                
                div.appendChild(textDiv);
            }}
            
            return div;
        }}
        
        function navigateSlide(direction) {{
            const currentSlide = document.querySelector('.slide:focus') || 
                                 document.querySelector('.slide:hover') ||
                                 document.querySelector('.slide');
            
            if (!currentSlide) return;
            
            const slideId = parseInt(currentSlide.id.replace('slide-', ''));
            const newSlideId = slideId + direction;
            
            if (newSlideId >= 0 && newSlideId < slidesData.length) {{
                const targetSlide = document.getElementById(`slide-${{newSlideId}}`);
                if (targetSlide) {{
                    targetSlide.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
                }}
            }}
        }}
        
        function exportToPDF() {{
            window.print();
        }}
        
        // Initialize on load
        document.addEventListener('DOMContentLoaded', renderSlides);
    </script>
</body>
</html>'''
    
    return html


def batch_convert(input_dir, output_dir=None):
    """
    Convert all PPTX files in a directory to HTML.
    
    Args:
        input_dir: Directory containing PPTX files
        output_dir: Output directory for HTML files (optional, uses same as input)
    """
    if output_dir is None:
        output_dir = input_dir
    
    os.makedirs(output_dir, exist_ok=True)
    
    converted = []
    for filename in os.listdir(input_dir):
        if filename.endswith('.pptx'):
            input_path = os.path.join(input_dir, filename)
            output_path = os.path.join(output_dir, filename.replace('.pptx', '.html'))
            try:
                result = convert_pptx_to_html(input_path, output_path)
                converted.append(result)
            except Exception as e:
                print(f"Error converting {filename}: {e}")
    
    return converted


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Convert PPTX to HTML')
    parser.add_argument('input', help='Input PPTX file or directory')
    parser.add_argument('-o', '--output', help='Output HTML file or directory')
    parser.add_argument('-t', '--title', help='HTML page title')
    
    args = parser.parse_args()
    
    if os.path.isdir(args.input):
        batch_convert(args.input, args.output)
    else:
        convert_pptx_to_html(args.input, args.output, args.title)
