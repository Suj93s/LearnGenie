import re

def clean_text(text):
    text = re.sub(r'\[.*?\]', '', text)   # remove [music]
    text = re.sub(r'http\S+', '', text)   # remove links
    text = re.sub(r'\s+', ' ', text)      # remove extra spaces
    return text.strip()