import os
import config as config 
from google.genai import types

schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Reads the contents of a file at the specified file_path, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the file to read, relative to the working directory.",
            ),
        },
        required=["file_path"],
    ),
)

def get_file_content(working_directory, file_path):
    '''
    Reads the contents of a file, ensuring it is within the working_directory and is a regular file, handles errors, and truncates long content.
    '''
    # 1. Safely construct the absolute file path
    try:
        # Get the absolute path of the working directory
        abs_working_directory = os.path.abspath(working_directory)
        #print(f"Absolute working directory: {abs_working_directory}")

        # Combine the working directory and file path to get the full path
        full_path =  os.path.join(abs_working_directory, file_path)
        #print(f"Full file path: {full_path}")

        # Get the canonical absolute path (resolves '..', symlinks, etc.)
        abs_full_path = os.path.abspath(full_path)  
        #print(f"Absolute full path: {abs_full_path}")

    except Exception as e:
        return f"Error: Failed to process paths: {e}"

    # 2. Check if the file_path is outside the working_directory
    if not abs_full_path.startswith(abs_working_directory):
        return (
            f'Error: Cannot read "{file_path} as it is outside the permitted working directory.'
        )
    
    # 3. Check if the file_path is not a file
    if not os.path.isfile(abs_full_path):
        return f'Error: File not found or is not a regular file: "{file_path}".'
    
    # 4. Read the file content
    try:
        # Define the max characters limit from config
        # Fall back to 10000 if config or MAX_CHARS is not defined
        max_chars = getattr(config, 'MAX_CHARS', 10000)

        with open(abs_full_path, 'r', encoding='utf-8') as f:
            # Read up to max_chars + 1 to check if truncation is needed
            content = f.read(max_chars + 1)

        # Check for truncation
        if len(content) > max_chars:
            content = content[:max_chars] + '[...File "{file_path}" truncated at 10000 characters]'
        print(f"Read content from {file_path} (length: {len(content)})")
        return content
    
    # 5. Handle file read errors
    except Exception as e:
        return f'Error: Failed to read file "{file_path}": {e}'
