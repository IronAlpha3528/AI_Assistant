import os
from langchain_core.tools import tool

@tool
def search_folder(path: str) -> list[str] | str:
    """Returns the contents of a specified folder."""
    try:
        if not os.path.exists(path):
            return f"Error: The path '{path}' does not exist."
        return os.listdir(path)
    except Exception as e:
        return f"An error occurred while listing the folder: {e}"

@tool
def get_file_content(path: str) -> str:
    """Get the contents of a file with the given path."""
    try:
        if not os.path.exists(path):
            return f"Error: The file '{path}' does not exist."
        with open(path, "r", encoding="utf-8") as file:
            return file.read()
    except Exception as e:
        return f"There was an error reading the file: {e}"

@tool
def update_file_content(path: str, content: str, target_content: str | None = None) -> str:
    """
    Update a file. If target_content is provided, it replaces the exact target_content string with content.
    If target_content is not provided, it completely overwrites the existing file with content.
    """
    try:
        if target_content:
            if not os.path.exists(path):
                return f"Error: The file '{path}' does not exist."
            with open(path, "r", encoding="utf-8") as file:
                file_text = file.read()
            if target_content not in file_text:
                return f"Error: target_content not found in {path}"
            new_text = file_text.replace(target_content, content)
            with open(path, "w", encoding="utf-8") as file:
                file.write(new_text)
            return f"Successfully replaced target text in file {path}"
        else:
            with open(path, "w", encoding="utf-8") as file:
                file.write(content)
            return f"Successfully completely overwrote file {path}"
    except Exception as e:
        return f"There was an error updating the file: {e}"
