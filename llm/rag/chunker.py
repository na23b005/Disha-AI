import re
from langchain_text_splitters import RecursiveCharacterTextSplitter

def chunk_sections(text):
    """One chunk per '### ' section, so short fact lists (e.g. all B.Tech branches + seats) stay together."""
    return [s.strip() for s in re.split(r"\n(?=### )", text) if s.strip().startswith("###")]

def chunk_text(text):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=60,
        separators=["\n\n", "\n", ".", " "]
    )
    return splitter.split_text(text)