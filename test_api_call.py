import requests
import json
import os

url = 'http://127.0.0.1:5000/process'

invoice_file = [f for f in os.listdir('uploads') if f.startswith('Invoice_')][0]

files = {
    'excel': open('uploads/CTL PAYMENT REQUEST FORMAT (6).xlsx', 'rb'),
    'invoice': open(f'uploads/{invoice_file}', 'rb'),
    'docket': open('uploads/Docket 2604.pdf', 'rb')
}

response = requests.post(url, files=files)
print(json.dumps(response.json(), indent=2))
