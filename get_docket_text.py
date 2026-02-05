
import os
from google.cloud import documentai

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'
PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'

def get_full_text(file_path):
    client = documentai.DocumentProcessorServiceClient()
    name = client.processor_path(PROJECT_ID, 'us', PROCESSOR_ID)
    with open(file_path, "rb") as f:
        image_content = f.read()
    mime_type = "application/pdf" if file_path.lower().endswith(".pdf") else "image/png"
    raw_document = documentai.RawDocument(content=image_content, mime_type=mime_type)
    request = documentai.ProcessRequest(name=name, raw_document=raw_document)
    result = client.process_document(request=request)
    return result.document.text

path = 'uploads/docket front page_2545.pdf'
text = get_full_text(path)
with open('docket_text_raw.txt', 'w', encoding='utf-8') as f:
    f.write(text)
print("Done")
