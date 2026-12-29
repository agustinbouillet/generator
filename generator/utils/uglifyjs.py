import subprocess
import sys

command = [
    'uglifyjs',
    '../src/js/utils.js',
    '--compress',
    'drop_console=true',
    '--mangle',
    '--output',
    '../dist/js/utils.js'
]

def compress_command(input_file:str, output_file:str) -> list:
    command = [
        'uglifyjs',
        f'{input_file}',
        '--compress',
        'drop_console=true',
        '--mangle',
        '--output',
        f'{output_file}'
    ]
    
    return command


def run_uglifyjs(files:list):
    """
    Executes the UglifyJS command and handles potential errors.
    """
    command = compress_command(files[0], files[1])
    print(f"Executing command: {' '.join(command)}\n")
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
        print("UglifyJS command executed successfully.")
        
    except FileNotFoundError:
        print(f"Error: The command '{command[0]}' was not found.", file=sys.stderr)
        print("Please ensure UglifyJS is installed and in your system's PATH.", file=sys.stderr)
        
    except subprocess.CalledProcessError as e:
        print(f"Error: Command failed with exit code {e.returncode}.", file=sys.stderr)
        print("--- Standard Output ---", file=sys.stderr)
        print(e.stdout, file=sys.stderr)
        print("--- Standard Error ---", file=sys.stderr)
        print(e.stderr, file=sys.stderr)
        
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)
