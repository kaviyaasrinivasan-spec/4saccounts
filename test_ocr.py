
import os
import io
from google.cloud import vision

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

def test_vision(file_path):
    try:
        client = vision.ImageAnnotatorClient()
        with io.open(file_path, 'rb') as image_file:
            content = image_file.read()
        
        image = vision.Image(content=content)
        response = client.text_detection(image=image)
        
        if response.error.message:
            print(f"Error: {response.error.message}")
            return
            
        texts = response.text_annotations
        if texts:
            print(f"Success! Extracted {len(texts[0].description)} characters.")
            print(f"Preview: {texts[0].description[:100]}")
        else:
            print("No text found.")
            
    except Exception as e:
        print(f"Exception: {e}")

# Test with one of the uploaded dockets
docket_path = 'uploads/docket front page_2545.pdf'
if os.path.exists(docket_path):
    print(f"Testing with {docket_path}")
    test_vision(docket_path)
else:
    print("Files not found.")
