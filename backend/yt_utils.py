import re

def extract_text_from_vtt(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()

    # Remove timestamps
    content = re.sub(r'\d{2}:\d{2}:\d{2}.\d{3} --> .*', '', content)

    # Remove WEBVTT header
    content = content.replace("WEBVTT", "")

    # Remove extra blank lines
    content = re.sub(r'\n+', '\n', content)

    return content.strip()