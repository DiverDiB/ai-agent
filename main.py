import os
import sys
import argparse
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.api_core import exceptions
from google.api_core.exceptions import ResourceExhausted
from config import MODEL_NAME, MAX_ITERATIONS

# Import the function schema
from functions.get_files_info import schema_get_files_info, get_files_info
from functions.get_file_content import schema_get_file_content, get_file_content
from functions.run_python_file import schema_run_python_file, run_python_file
from functions.write_file import schema_write_file, write_file

# Define available functions
available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info,
        schema_get_file_content,
        schema_run_python_file,
        schema_write_file
    ]
)

# --- Dictionary to map function names to their implementations ---
FUNCTION_MAP = {
    "get_files_info": get_files_info,
    "get_file_content": get_file_content,
    "run_python_file": run_python_file,
    "write_file": write_file
}

def get_cli_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="AI Agent CLI.")

    # Define the first positional argument for the user prompt
    parser.add_argument(
        "prompt",
        type=str,
        help="The user prompt to send to the AI agent." 
    )

    # Define optional verbose flag
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging."
    )

    return parser.parse_args()

def call_function(function_call_part, verbose=False):
    """Call the appropriate function based on the function call part."""
    function_name = function_call_part.name
    function_args = function_call_part.args

    # Verbose logging
    if is_verbose_set:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")
    print(f" - with args: {function_call_part.args}")

    # Handle invalid function name
    if function_name not in FUNCTION_MAP:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={
                        "error": f"Unknown function: {function_name}"
                    },
                )
            ],
        )
    
    # Prepare arguments for the actual function call
    func_to_call = FUNCTION_MAP[function_name]

    # Manually add the "working_directory" argument
    call_args = function_args.copy()
    call_args["working_directory"] = "./calculator"

    # Actually call the function
    try:
        function_result = func_to_call(**call_args)

    except Exception as e:
        # Handle exceptions during function execution
        error_message = f"Error executing function {function_name}: {str(e)}"
        print(f"FATAL ERROR: {error_message}", file=sys.stderr)
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={
                        "error": error_message
                    },
                )
            ],
        )
    
    # Return types.Content with a from_function_response describing the result
    return types.Content(
        role="tool",
        parts=[
            types.Part.from_function_response(
                name=function_name,
                response={
                    "result": function_result
                },
            )
        ],
    )

def main():
    function_call_results = []

    system_prompt = """
    You are a helpful AI coding agent.

    When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

    - List files and directories
    - Read file contents
    - Execute Python files with optional arguments
    - Write or overwrite files

    All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
    """

    # Load environment variables
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    # if no prompt is provided, log and exit
    if len(sys.argv) < 2:
        print("Please provide a prompt in quotes as a command line argument.")
        sys.exit(1)

    # Get the user prompt from command line arguments
    user_prompt = sys.argv[1]
    messages = [
        types.Content(
            role="user", 
            parts=[
                types.Part(
                    text=user_prompt
                )
            ]
        ),
    ]

    # Call in a loop, 20 times max
    # Use try-except to catch any exceptions
    # After each call of generate_content, determine if model is finished, determined if
    # no candidate response contains a function call and response.text is non-empty
    # If finished, print the final response and break out of the loop
    for iteration in range(MAX_ITERATIONS):

        try:
            # Attempt the API call
            response = client.models.generate_content(
                model=MODEL_NAME, 
                contents=messages,
                config=types.GenerateContentConfig(
                    tools=[available_functions],
                    system_instruction=system_prompt,
                    temperature=0.0
                )
            )
        # Catch ResourceExhausted exceptions specifically
        except ResourceExhausted as ree:
            print(f"--- ⚠️ Rate Limit Exceeded: {str(ree)} on iteration {iteration + 1} ---", file=sys.stderr)
            sys.exit(1)
        # Catch any other exceptions
        except Exception as e:
            print(f"FATAL ERROR: Exception during model call: {str(e)}", file=sys.stderr)
            sys.exit(1)

        # Check if the model is finished    
        has_function_call = any(
            # The function_call is inside the parts list of the candidate's content
            part.function_call
            for candidate in response.candidates
            for part in candidate.content.parts
        )

        is_finished = (
            not has_function_call 
            and response.text != ""
        )
        if is_finished:
            print("Final Response:")
            print(response.text)
            break

        # Append the model's response to the messages list
        for candidate in response.candidates:
            messages.append(candidate.content)

        # Process function calls if any
        if response.function_calls:
            # Clear previous function call results
            function_call_results = []

            for function_call_part in response.function_calls:
                # Print the function call information in the required format
                # The corrected line using str()
                function_call_result = call_function(function_call_part, verbose=is_verbose_set)

                # Check if the result has the expected structure
                if not (function_call_result.parts
                        and function_call_result.parts[0].function_response
                        and function_call_result.parts[0].function_response.response):
                    raise Exception("Function did not return a valid response.")

                # Append the function call result to the list
                function_call_results.append(function_call_result.parts[0])

            if function_call_results:
                tool_response_content = types.Content(
                    role="user",
                    parts=function_call_results
                )
                messages.append(tool_response_content)

            if is_verbose_set:
                response_data = function_call_result.parts[0].function_response.response
                # Print the dictionary contents
                print(f"-> {response_data}")
        else:
            # Handle normal text response
            print("Response:", response)

if __name__ == "__main__":
    args = get_cli_args()
    is_verbose_set = args.verbose

    main()
