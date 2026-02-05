
import os
import io
import fitz
from google.cloud import vision

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def get_text_from_vision(file_path):
    print(f"Processing: {file_path}")
    try:
        client = vision.ImageAnnotatorClient()
        full_text = ""

        if file_path.lower().endswith('.pdf'):
            doc = fitz.open(file_path)
            for page_index in range(len(doc)):
                page = doc.load_page(page_index)
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img_bytes = pix.tobytes("png")
                
                image = vision.Image(content=img_bytes)
                response = client.text_detection(image=image)
                if response.text_annotations:
                    full_text += response.text_annotations[0].description + "\n"
            doc.close()
            return full_text
        else:
            with io.open(file_path, 'rb') as image_file:
                content = image_file.read()
            image = vision.Image(content=content)
            response = client.text_detection(image=image)
            if response.text_annotations:
                return response.text_annotations[0].description
    except Exception as e:
        print(f"Error: {e}")
    return ""

path = 'uploads/2554_001.pdf'
text = get_text_from_vision(path)
print("--- EXTRACTED TEXT ---")
print(text)
print("----------------------")
