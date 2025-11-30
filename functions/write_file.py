import os
from google.genai import types

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Writes or overwrites content to a file at the specified file_path.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the Python file to execute, relative to the working directory.",
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The entire content to write to the file.",
            ),
        },
        required=["file_path", "content"],
    ),
)

def write_file(working_directory, file_path, content):
    '''
    Writes content to a file, ensuring it is within the working_directory and handles errors.
    '''

    # 1. Safely construct the absolute file path
    try:
        # Get the absolute path of the working directory
        abs_working_directory = os.path.abspath(working_directory)

        # Combine the working directory and file path to get the full path
        full_path =  os.path.join(abs_working_directory, file_path)

        # Get the canonical absolute path (resolves '..', symlinks, etc.)
        abs_full_path = os.path.abspath(full_path)  

    except Exception as e:
        return f"Error: Failed to process paths: {e}"

    # 2. Check if the file_path is outside the working_directory
    if not abs_full_path.startswith(abs_working_directory):
        return (
            f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory.'
        )

    # 3. Write the file content
    try:
        # Ensure the directory exists
        os.makedirs(os.path.dirname(abs_full_path), exist_ok=True)

        with open(abs_full_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    
    # 4. Handle file write errors
    except Exception as e:
        return f'Error: Failed to write file "{file_path}": {e}'