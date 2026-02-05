
import os
import io
from google.cloud import documentai

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'

def analyze_docket(file_path, log):
    log.write(f"\n--- Analyzing Docket: {file_path} ---\n")
    try:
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
            log.write(f"Page {page.page_number}\n")
            all_text_segments = []
            for paragraph in page.paragraphs:
                text = ""
                for segment in paragraph.layout.text_anchor.text_segments:
                    text += document.text[segment.start_index:segment.end_index]
                
                vertices = paragraph.layout.bounding_poly.normalized_vertices
                x_center = sum(v.x for v in vertices) / len(vertices)
                y_center = sum(v.y for v in vertices) / len(vertices)
                
                all_text_segments.append({
                    "text": text.strip(),
                    "x": x_center,
                    "y": y_center
                })
            
            all_text_segments.sort(key=lambda item: (item['y'], item['x']))
            
            rows = []
            if all_text_segments:
                current_row = [all_text_segments[0]]
                for i in range(1, len(all_text_segments)):
                    if abs(all_text_segments[i]['y'] - current_row[0]['y']) < 0.01:
                        current_row.append(all_text_segments[i])
                    else:
                        rows.append(current_row)
                        current_row = [all_text_segments[i]]
                rows.append(current_row)
            
            for row in rows:
                row.sort(key=lambda x: x['x'])
                line_str = " | ".join([f"[{item['x']:.2f}] {item['text']}" for item in row])
                log.write(line_str + "\n")
                
    except Exception as e:
        log.write(f"Error: {e}\n")

with open('docket_analysis_log.txt', 'w', encoding='utf-8') as log:
    analyze_docket('uploads/docket front page_2545.pdf', log)
    analyze_docket('uploads/2556_001.pdf', log)

