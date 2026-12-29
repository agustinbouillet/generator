import subprocess
import sys


def compress_command(input_file:str, output_file:str) -> list:
    command = [
        'html-minifier',
        '--collapse-whitespace',
        '--remove-comments',
        '--remove-redundant-attributes',
        # '--remove-script-type-attributes',
        '--minify-css',
        '--minify-js',
        '--output', f'{output_file}', f'{input_file}'
    ]

    return command


def run_html(files:list):
    """
    Executes the HTML command and handles potential errors.
    """
    command = compress_command(files[0], files[1])
    print(f"Executing command: {' '.join(command)}\n")
    try:
        subprocess.run(command,capture_output=True, check=True, text=True)
        print("HTML command executed successfully.")
        
    except FileNotFoundError:
        print(f"Error: The command '{command[0]}' was not found.", file=sys.stderr)
        print("Please ensure HTML is installed and in your system's PATH.", file=sys.stderr)
        
    except subprocess.CalledProcessError as e:
        print(f"Error: Command failed with exit code {e.returncode}.", file=sys.stderr)
        print("--- Standard Output ---", file=sys.stderr)
        print(e.stdout, file=sys.stderr)
        print("--- Standard Error ---", file=sys.stderr)
        print(e.stderr, file=sys.stderr)
        
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)
