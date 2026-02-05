
import os
import io
import fitz
from google.cloud import vision
from google.api_core import exceptions

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def test_ocr():
    client = vision.ImageAnnotatorClient()
    path = 'uploads/2554_001.pdf'
    
    doc = fitz.open(path)
    page = doc.load_page(0)
    pix = page.get_pixmap()
    content = pix.tobytes("png")
    
    image = vision.Image(content=content)
    try:
        response = client.text_detection(image=image)
        if response.error.message:
            print("GOOGLE API ERROR:")
            print(response.error.message)
        else:
            print("SUCCESS! API is working.")
    except Exception as e:
        print(f"Exception: {e}")

test_ocr()
