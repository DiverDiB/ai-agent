import subprocess
import os
import sys
from google.genai import types

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Executes a Python file at the specified file_path with optional command-line arguments.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the Python file to execute, relative to the working directory.",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(
                    type=types.Type.STRING,
                ),
                description="Optional list of command-line arguments to pass to the Python file.",
            ),
        },
        required=["file_path"],
    ),
)

def run_python_file(working_directory: str, file_path: str, args: list = []) -> str:
    """
    Executes a Python file within a specified working directory with a timeout.
    """
    
    # 1. Check if file_path is outside the working_directory
    abs_working_dir = os.path.abspath(working_directory)
    #print(f"Absolute working directory: {abs_working_dir}")
    abs_file_path = os.path.abspath(os.path.join(working_directory, file_path))
    #print(f"Absolute file path: {abs_file_path}")
    
    if not abs_file_path.startswith(abs_working_dir):
        return (
            f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
        )

    # 2. Check if the file_path exists
    if not os.path.exists(abs_file_path):
        return f'Error: File "{file_path}" not found.'

    # 3. Check if the file ends with ".py"
    if not abs_file_path.lower().endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'

    # Prepare the command for subprocess.run
    # Use sys.executable to ensure the correct Python interpreter is called
    command = [sys.executable, abs_file_path] + args
    
    try:
        # 5. Use subprocess.run to execute the Python file
        #print(f"Executing command: {' '.join(command)} in {working_directory}")
        completed_process = subprocess.run(
            command,
            cwd=working_directory,  # Set the working directory
            timeout=30,             # Set a timeout of 30 seconds
            capture_output=True,    # Capture stdout and stderr
            text=True,              # Decode output as text
            check=False             # Don't raise an exception for non-zero exit codes
        )

        stdout = completed_process.stdout
        #print(f"STDOUT: {stdout}")
        stderr = completed_process.stderr
        #print(f"STDERR: {stderr}")
        output_parts = []

        # 6. Return a string with the output formatted
        
        # 6.1. STDOUT and STDERR prefixes
        if stdout:
            output_parts.append(f"STDOUT: {stdout.strip()}")
        if stderr:
            output_parts.append(f"STDERR: {stderr.strip()}")
        
        # 6.2. Non-zero exit code
        if completed_process.returncode != 0:
            output_parts.append(f"Process exited with code {completed_process.returncode}")

        # 6.3. If no output is produced
        if not output_parts:
            return "No output produced."
        
        # Combine all parts with newlines
        return "\n".join(output_parts)

    except subprocess.TimeoutExpired:
        return "Error: executing Python file: Timeout after 30 seconds."
    except Exception as e:
        # 6.4. If any exceptions occur during execution
        return f"Error: executing Python file: {e}"