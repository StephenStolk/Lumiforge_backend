import hashlib
import PyPDF2
import io

def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
    text = ""
    
    for page in reader.pages:
        text += page.extract_text() or ""
        
    return text.strip()

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    words = text.split()
    chunks = []
    start = 0
    
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start: end])
        chunks.append(chunk)
        start += chunk_size - overlap
    
    return chunks

def hash_document(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()