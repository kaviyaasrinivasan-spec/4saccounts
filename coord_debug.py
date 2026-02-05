
import os
from google.cloud import documentai

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'
PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'

def analyze_docket(file_path):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, 'us', PROCESSOR_ID)
    with open(file_path, "rb") as f:
        image_content = f.read()
    mime_type = "application/pdf" if file_path.lower().endswith(".pdf") else "image/png"
    raw_document = documentai.RawDocument(content=image_content, mime_type=mime_type)
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    
    document = result.document
    for page in document.pages:
        for paragraph in page.paragraphs:
            text = ""
            for segment in paragraph.layout.text_anchor.text_segments:
                text += document.text[segment.start_index:segment.end_index]
            
            vertices = paragraph.layout.bounding_poly.normalized_vertices
            x = sum(v.x for v in vertices) / len(vertices)
            y = sum(v.y for v in vertices) / len(vertices)
            import re
            clean_text = text.strip().upper()
            if 'AMOUNT' in clean_text or re.search(r'\d', clean_text):
                print(f"[{x:.3f}, {y:.3f}] {text.strip()}")



analyze_docket('uploads/2554_001.pdf')
