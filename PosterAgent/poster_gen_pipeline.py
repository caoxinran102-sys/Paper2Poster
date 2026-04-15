import argparse
import time
import os
import shutil

from dotenv import load_dotenv

# Load environment variables and setup workspace
load_dotenv()

# Import workspace utilities
from utils.config_utils import get_workspace_dir, get_output_dir, get_log_dir

from utils.wei_utils import get_agent_config
from PosterAgent.parse_raw import parse_raw, gen_image_and_table
from PosterAgent.gen_outline_layout import filter_image_table, gen_outline_layout
from PosterAgent.gen_poster_content import gen_poster_content
from PosterAgent.fill_and_style import fill_poster_content, stylize_poster
from PosterAgent.deoverflow import deoverflow
from PosterAgent.apply_theme import poster_apply_theme

# Import HTML converter
try:
    from utils.pptx_to_html import convert_pptx_to_html
    HTML_SUPPORT = True
except ImportError:
    HTML_SUPPORT = False
    print("Warning: HTML conversion module not available")


def ensure_workspace_dirs():
    """Ensure all required workspace directories exist."""
    workspace = get_workspace_dir()
    get_output_dir('generated_posters')
    get_output_dir('images_and_tables')
    get_output_dir('contents')
    get_output_dir('checkpoints')
    get_output_dir('tmp')
    get_output_dir('outlines')
    get_output_dir('log')
    print(f"Workspace directory: {workspace}")
    return workspace


def copy_output_to_workspace(source_file, subdir='generated_posters'):
    """Copy generated file to workspace directory."""
    if not os.path.exists(source_file):
        return None
    
    workspace = get_workspace_dir()
    dest_dir = os.path.join(workspace, subdir)
    os.makedirs(dest_dir, exist_ok=True)
    
    filename = os.path.basename(source_file)
    dest_path = os.path.join(dest_dir, filename)
    
    shutil.copy2(source_file, dest_path)
    return dest_path


def generate_html_output(pptx_path, output_name=None):
    """Generate HTML output from PPTX file."""
    if not HTML_SUPPORT:
        return None
    
    if not os.path.exists(pptx_path):
        print(f"Warning: PPTX file not found for HTML conversion: {pptx_path}")
        return None
    
    workspace = get_workspace_dir()
    html_dir = os.path.join(workspace, 'generated_posters')
    os.makedirs(html_dir, exist_ok=True)
    
    if output_name is None:
        output_name = os.path.splitext(os.path.basename(pptx_path))[0]
    
    html_path = os.path.join(html_dir, f"{output_name}.html")
    
    try:
        result = convert_pptx_to_html(pptx_path, html_path, title=output_name)
        print(f"HTML generated: {result}")
        return result
    except Exception as e:
        print(f"Error generating HTML: {e}")
        return None


if __name__ == '__main__':
    # Ensure workspace directories exist
    workspace = ensure_workspace_dirs()
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--poster_name', type=str, default=None)
    parser.add_argument('--model_name', type=str, default='4o')
    parser.add_argument('--poster_path', type=str, required=True)
    parser.add_argument('--index', type=int, default=0)
    parser.add_argument('--template_path', type=str, default=None)
    parser.add_argument('--max_retry', type=int, default=3)
    parser.add_argument('--output_dir', type=str, default=None, 
                        help='Output directory (defaults to D:\\paper2poster_workspace)')
    args = parser.parse_args()

    start_time = time.time()

    actor_config = get_agent_config(args.model_name)
    critic_config = get_agent_config(args.model_name)

    if args.poster_name is None:
        args.poster_name = args.poster_path.split('/')[-1].replace('.pdf', '').replace(' ', '_')

    total_input_token, total_output_token = 0, 0
    
    # Parse raw content
    input_token, output_token = parse_raw(args, actor_config)
    total_input_token += input_token
    total_output_token += output_token

    # Generate images and tables
    _, _ = gen_image_and_table(args)

    print()
    print(f'Parsing token consumption: {input_token} -> {output_token}')

    input_token, output_token = filter_image_table(args, actor_config)
    total_input_token += input_token
    total_output_token += output_token
    print()
    print(f'Filter images and tables token consumption: {input_token} -> {output_token}')

    input_token, output_token = gen_outline_layout(args, actor_config, critic_config)
    total_input_token += input_token
    total_output_token += output_token
    print()
    print(f'Generate outline and layout token consumption: {input_token} -> {output_token}')
    
    input_token, output_token = gen_poster_content(args, actor_config)
    total_input_token += input_token
    total_output_token += output_token
    print()
    print(f'Generate poster content token consumption: {input_token} -> {output_token}')

    input_token, output_token = fill_poster_content(args, actor_config)
    total_input_token += input_token
    total_output_token += output_token
    print()
    print(f'Fill poster content token consumption: {input_token} -> {output_token}')

    input_token, output_token = stylize_poster(args, actor_config)
    total_input_token += input_token
    total_output_token += output_token
    print()
    print(f'Stylize poster token consumption: {input_token} -> {output_token}')

    input_token, output_token = deoverflow(args, actor_config, critic_config)
    total_input_token += input_token
    total_output_token += output_token
    print()
    print(f'Deoverflow token consumption: {input_token} -> {output_token}')

    if args.template_path is not None:
        input_token, output_token = poster_apply_theme(args, actor_config, critic_config)
        total_input_token += input_token
        total_output_token += output_token
        print()
        print(f'Apply theme token consumption: {input_token} -> {output_token}')

    print()
    print(f'Total token consumption: {total_input_token} -> {total_output_token}')

    end_time = time.time()
    elapsed_time = end_time - start_time
    # Convert to hh:mm:ss format
    hours, rem = divmod(elapsed_time, 3600)
    minutes, seconds = divmod(rem, 60)

    print(f"Execution Time: {int(hours):02}:{int(minutes):02}:{int(seconds):02}")

    # Save log to workspace directory
    log_dir = get_log_dir()
    log_path = os.path.join(log_dir, f'{args.model_name}_{args.poster_name}_{args.index}_log.txt')
    with open(log_path, 'w', encoding='utf-8') as f:
        f.write(f'Total token consumption: {total_input_token} -> {total_output_token}\n')
        f.write(f'Execution Time: {int(hours):02}:{int(minutes):02}:{int(seconds):02}\n')
        f.write(f'Workspace: {workspace}\n')
    print(f"Log saved to: {log_path}")

    # Copy final poster to workspace and generate HTML
    poster_path = 'poster.pptx'
    if os.path.exists(poster_path):
        # Copy to workspace
        workspace_poster = copy_output_to_workspace(poster_path)
        print(f"Poster saved to workspace: {workspace_poster}")
        
        # Generate HTML version
        print("\nGenerating HTML output...")
        html_path = generate_html_output(poster_path, args.poster_name)
        if html_path:
            print(f"HTML poster generated: {html_path}")
        else:
            print("HTML generation skipped or failed")
    else:
        print(f"Warning: Final poster not found at {poster_path}")
    
    print(f"\nAll outputs saved to: {workspace}")
        