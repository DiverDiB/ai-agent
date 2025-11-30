import os
from google.genai import types

schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list file content from, relative to the working directory. If not provided, lists file content in the working directory itself.",
            ),
        },
        required=["directory"],
    ),
)

def get_files_info(working_directory, directory="."):
    # Call to check_directory_boundaries: Construct full path, get absolute path, and check boundaries)
    in_boundary, abs_full_path = check_directory_boundary(working_directory, directory)

    if not in_boundary:
        return abs_full_path  # This is the error string from boundary check
    
    # Check if the resulting absolute path is a directory
    if not os.path.isdir(abs_full_path):
        # The selected text instruction: return an error string
        return f'Error: "{directory}" is not a directory'

    try:
        # List to hold the formatted strings
        file_info_list = []

        # Iterate over items in the directory
        with os.scandir(abs_full_path) as entries:
            for entry in entries:
                # Get metadata using DirEntry methods
                name = entry.name

                # Handle exceptions here if file is deleted mid-scan
                try:
                    is_directory = entry.is_dir()
                    # entry.state() is efficient as it often retrieves info
                    # from the directory listing itself (PEP 471)
                    size = entry.stat().st_size
                except OSError as e:
                    # Handle case where file might be inaccessible or deleted
                    file_info_list.append(f'- {name}: Error fetching metadata({e})')
                    continue

                # Format the required string
                info_string = (
                    f'- {name}: file_size={size} bytes, is_dir={is_directory}'
                )
                file_info_list.append(info_string)
        # Join the formatted strings and return
        return "\n".join(file_info_list)
    except Exception as e:
        return f"Error: {e}"


def check_directory_boundary(working_directory, directory):
    full_path = os.path.join(working_directory, directory)
    absolute_path = os.path.abspath(full_path)

    # See if absolute path starts with absolute path of working_directory
    working_directory_abs = os.path.abspath(working_directory)
    if not absolute_path.startswith(working_directory_abs):
        return False, f"Error: Cannot list {directory} as it is outside the permitted working directory."
    return True, absolute_path