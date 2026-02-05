import os
import io
import pandas as pd
import pdfplumber
import re
import json
import subprocess
import threading
import time
from datetime import datetime
from flask import Flask, render_template, request, jsonify, url_for, redirect, session
import psycopg2
from psycopg2.extras import RealDictCursor
from db_manager import get_pending_jobs, update_job_results, get_db_connection, init_db
from google.cloud import documentai

# Document AI Config
PROCESSOR_ID = '91a3ccbac8c501f8'
PROJECT_ID = 'silken-obelisk-468109-i6'
LOCATION = 'us'

# Set Google Credentials
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'google_key.json'

from flask_session import Session

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
app.secret_key = "super_secret_key_4s"
Session(app)
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Certificate Config
CERT_FILE = 'certificates.json'
CERT_FOLDER = os.path.join(UPLOAD_FOLDER, 'certificates')
os.makedirs(CERT_FOLDER, exist_ok=True)

def load_certificates():
    try:
        if os.path.exists(CERT_FILE):
            with open(CERT_FILE, 'r') as f:
                return json.load(f)
    except: pass
    return {}

def save_certificates(data):
    with open(CERT_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def normalize_name(n):
    return re.sub(r'[^A-Z0-9]', '', str(n).upper())

def clean_format(val):
    if val is None or str(val).lower() == 'nan': return None
    try:
        fval = float(str(val).replace(',','').replace('₹','').strip())
        if fval == int(fval): return str(int(fval))
        return str(round(fval, 2))
    except: return str(val)

def extract_amounts_docai(file_path):
    """Processes PDF with DocAI and sums all 'TOTAL AMOUNT DUE' matches with robust patterns"""
    try:
        client = documentai.DocumentProcessorServiceClient()
        name = client.processor_path(PROJECT_ID, LOCATION, PROCESSOR_ID)
        
        with open(file_path, "rb") as f:
            content = f.read()
            
        raw_document = documentai.RawDocument(content=content, mime_type="application/pdf")
        request = documentai.ProcessRequest(name=name, raw_document=raw_document)
        result = client.process_document(request=request)
        
        text = result.document.text
        # FLATTEN text
        flat_text = " ".join(text.split())
        # Normalize: Upper, Replace O with 0
        norm_text = flat_text.upper().replace('O', '0')
        
        # QUALITY FIX: Remove spaces inside numbers (e.g., "37 730 . 50" -> "37730.50")
        # 1. Remove spaces between digits: "37 730" -> "37730"
        norm_text = re.sub(r'(\d)\s+(?=\d)', r'\1', norm_text)
        # 2. Remove spaces around decimal: "37730 . 50" -> "37730.50"
        norm_text = re.sub(r'(\d)\s*\.\s*(\d)', r'\1.\2', norm_text)
        # 3. Remove commas: "37,730.50" -> "37730.50"
        norm_text = norm_text.replace(',', '')
        
        amounts = []
        
        # --- Pattern 1: Screenshot Based (Priority) ---
        # FORCE DECIMAL MATCH (\d+\.\d+) to extract 19991.56 and avoid HSN 996711
        figure_matches = re.findall(r'T[O0]TAL\s+AM[O0]UNT\s+DUE.*?\([1ln][nN]\s+F[1lI]GURE\)\s*[:;]?\s*.*?([\d,]+\.\d+)', norm_text, re.IGNORECASE)
        for m in figure_matches:
             try:
                 val = float(m.replace(',', ''))
                 if val > 100 and val not in amounts: amounts.append(val)
             except: pass

        # --- Pattern 2: Strict Pattern (Original) ---
        if not amounts:
             # FORCE DECIMAL MATCH
            strict_matches = re.findall(r'T[O0]TAL\s+AM[O0]UNT\s+DUE.*?INR.*?[O0]NLY\s*([\d,]+\.\d+)', norm_text, re.IGNORECASE)
            for m in strict_matches:
                 try:
                     val = float(m.replace(',', ''))
                     if val > 100 and val not in amounts: amounts.append(val)
                 except: pass

        # --- Pattern 3: "ONLY" Pattern (End of Line) ---
        if not amounts:
             # FORCE DECIMAL MATCH
            only_matches = re.findall(r'O[N0]LY\s*.*?([\d,]+\.\d+)', norm_text, re.IGNORECASE)
            for m in only_matches:
                 try:
                    val = float(m.replace(',', ''))
                    # Filter: Only accept if it looks like an invoice total (e.g. has decimals, > 100)
                    if val > 100 and val not in amounts: 
                        # Extra check: Is it near "Total"?
                        idx = norm_text.find(m)
                        if idx != -1 and "TOTAL" in norm_text[max(0, idx-200):idx+200]:
                            amounts.append(val)
                 except: pass

        # --- Pattern 4: Generic Relaxed Pattern (Improved) ---
        if not amounts:
            print("⚠️ Specific patterns failed. Searching for the FINAL number after TOTAL AMOUNT/INR/BALANCE...")
            # Look for Keywords: TOTAL AMOUNT DUE, TOTAL INR, SUBTOTAL, BALANCE DUE
            keywords = r'(T[O0]TAL\s+AM[O0]UNT\s+DUE|T[O0]TAL\s+INR|SUBT[O0]TAL|BALANCE\s+DUE)'
            for match in re.finditer(keywords, norm_text):
                start = match.end()
                window = norm_text[start:start+350]
                
                # Find all numbers with decimals in this window
                all_nums = re.findall(r'(\d+\.\d{1,2})', window)
                if all_nums:
                    final_candidate = float(all_nums[-1])
                    if final_candidate > 100 and final_candidate not in [996711.0, 996799.0] and final_candidate not in amounts:
                        amounts.append(final_candidate)
                        print(f"   -> Captured Total from Window: {final_candidate}")

        # --- Pattern 5: Wan Hai specific Table Pattern ---
        if not amounts:
            # Look for SUBTOTAL followed by SGST/CGST then TOTAL
            table_match = re.search(r'SUBT[O0]TAL.*?T[O0]TAL\s+INR\s*(\d+\.\d+)', norm_text)
            if table_match:
                val = float(table_match.group(1))
                amounts.append(val)
                print(f"   -> Captured Total from Table Pattern: {val}")
        
        # New: Capture SUBTOTAL and TOTAL INR for 2% TDS cases
        subtotal = 0.0
        # Robust SUBTOTAL lookup - Handle "Header Row ... Value Row" format
        # Looking for S U B T O T A L or SUBTOTAL or SUB-TOTAL
        sb_keywords = r'(S\s*U\s*B\s*T\s*O\s*T\s*A\s*L|SUB-T[O0]TAL|SUBT[O0]TAL)'
        for match in re.finditer(sb_keywords, norm_text):
            window = norm_text[match.end():match.end()+250]
            nums = re.findall(r'(\d+\.\d{1,2})', window)
            if nums:
                subtotal = float(nums[0]) # First number is likely subtotal
                break
        
        # Robust TOTAL INR lookup
        total_inr = 0.0
        ti_keywords = r'(T\s*O\s*T\s*A\s*L\s*I\s*N\s*R|T[O0]TAL\s+INR|T[O0]TAL\s+CHARGES)'
        for match in re.finditer(ti_keywords, norm_text):
            window = norm_text[match.end():match.end()+250]
            nums = re.findall(r'(\d+\.\d{1,2})', window)
            if nums:
                total_inr = float(nums[-1]) # Last number is likely the final total
                break
        
        if total_inr == 0:
            # Fallback to simple regex if window search failed
            ti_matches = re.findall(r'T[O0]TAL\s+INR\s*[:;]?\s*(\d+\.\d+)', norm_text)
            if not ti_matches: ti_matches = re.findall(r'T[O0]TAL\s+CHARGES\s*[:;]?\s*(\d+\.\d+)', norm_text)
            if ti_matches: total_inr = float(ti_matches[0])

        # If we didn't find any amounts but found a total_inr, use it
        if not amounts and total_inr > 100:
            amounts.append(total_inr)
            print(f"   -> Using TOTAL INR as main amount: {total_inr}")
        
        if not amounts and subtotal > 100:
            # Fallback to subtotal if nothing else
            amounts.append(subtotal)
            print(f"   -> Using SUBTOTAL as fallback amount: {subtotal}")
        
        # NEW: If still no amounts, look for 'TOTAL AMOUNT' table header pattern
        if not amounts:
            print("⚠️ Trying TOTAL AMOUNT table pattern...")
            ta_match = re.search(r'T[O0]TAL\s+AM[O0]UNT', norm_text)
            if ta_match:
                # Get all numbers after this header (within 1000 chars to capture table bottom)
                window = norm_text[ta_match.end():ta_match.end()+1000]
                nums = re.findall(r'(\d+\.\d{1,2})', window)
                if nums:
                    # Filter: Only amounts between 100 and 500000 (avoid IDs/phone numbers)
                    valid_nums = [float(n) for n in nums if 100 < float(n) < 500000]
                    if valid_nums and len(valid_nums) >= 2:
                        # CTL style: Last 2 numbers are likely SUBTOTAL and TOTAL
                        # Sort to get the two largest
                        sorted_nums = sorted(valid_nums, reverse=True)
                        total_inr = sorted_nums[0]  # Largest = Total
                        subtotal = sorted_nums[1]   # Second largest = Subtotal
                        amounts.append(total_inr)
                        print(f"   -> Captured from TOTAL AMOUNT table:")
                        print(f"      Subtotal: {subtotal}, Total: {total_inr}")
                    elif valid_nums:
                        # Only one number found, use it as total
                        total_inr = max(valid_nums)
                        amounts.append(total_inr)
                        print(f"   -> Captured from TOTAL AMOUNT table: {total_inr}")
        
        # Correction for CTL: If subtotal == total_inr (duplicate pick), try finding separate 'AMOUNT' total
        if subtotal == total_inr and total_inr > 0:
             print("⚠️ Subtotal equals Total. Looking for separate AMOUNT column...")
             # Look for "AMOUNT" header followed by numbers
             amt_match = re.search(r'\bAM[O0]UNT\b', norm_text)
             if amt_match:
                 # Look in a smaller window around "AMOUNT" header to find its column total
                 # But since totals are at bottom, we search large window but filter carefully
                 window = norm_text[amt_match.end():amt_match.end()+1500]
                 nums = re.findall(r'(\d+\.\d{1,2})', window)
                 if nums:
                     valid_sub = [float(n) for n in nums if 100 < float(n) < total_inr] # Must be less than Total
                     if valid_sub:
                         # The largest number less than Total is likely the Subtotal
                         subtotal = max(valid_sub)
                         print(f"   -> Corrected Subtotal from AMOUNT column: {subtotal}")


        # NEW: Extract B/L No or MBL/MAWB from PDF text
        tracking_nums = []
        # Pattern for B/L No, MBL, MAWB followed by alphanumeric string
        track_patterns = [
            r'B/L[ \.]*N[O0][\.\s:]+([A-Z0-9]{5,})', 
            r'M[B0]L[ \.]*N[O0][\.\s:]+([A-Z0-9]{5,})',
            r'MAWB[\s:]+([A-Z0-9-]{5,})',
            r'BILL\s+OF\s+LADING[\s:]+([A-Z0-9]{5,})'
        ]
        for p in track_patterns:
            matches = re.findall(p, norm_text, re.IGNORECASE)
            for m in matches:
                if m not in tracking_nums: tracking_nums.append(m.strip())

        if not amounts:
             print(f"❌ No amounts found in {file_path}")
             return {
                "amount": 0.0, 
                "calculation": "0.00 (Not Found)", 
                "text": text, 
                "subtotal": 0.0, 
                "total_inr": 0.0,
                "tracking_nums": tracking_nums,
                "filename": os.path.basename(file_path)
             }

        total_sum = sum(amounts)
        calc_str = " + ".join([f"{a:.2f}" for a in amounts]) + f" = {total_sum:.2f}" if len(amounts) > 1 else f"{total_sum:.2f}"

        return {
            "amount": total_sum, 
            "calculation": calc_str, 
            "text": text, 
            "subtotal": subtotal, 
            "total_inr": total_inr if total_inr > 0 else total_sum,
            "tracking_nums": tracking_nums,
            "filename": os.path.basename(file_path)
        }
    except Exception as e:
        print(f"DocAI Error for {file_path}: {e}")
        return {
            "amount": 0.0, 
            "calculation": "Error", 
            "text": "", 
            "subtotal": 0.0, 
            "total_inr": 0.0,
            "tracking_nums": [],
            "filename": os.path.basename(file_path)
        }

def run_verification(excel_path, invoice_paths):
    """Core verification logic using Document AI and MBL No matching"""
    processed_invoices = []
    for path in invoice_paths:
        data = extract_amounts_docai(path)
        processed_invoices.append({
            "total": data["amount"],
            "subtotal": data["subtotal"],
            "total_inr": data["total_inr"],
            "calculation": data["calculation"],
            "text": data["text"],
            "tracking_nums": data.get("tracking_nums", []),
            "filename": data["filename"],
            "used": False
        })

    # Excel Processing
    try:
        raw_df = pd.read_excel(excel_path, header=None)
        # Find header row by looking for FAVOURING NAME first
        header_idx = 0
        for i, row in raw_df.iterrows():
            row_vals = [str(v).upper() for v in row.values]
            if any("FAVOURING NAME" in v or "IMPORTER" in v or "MAWB" in v for v in row_vals):
                header_idx = i; break
        
        df = pd.read_excel(excel_path, header=header_idx)
        df.columns = [str(c).strip().upper() for c in df.columns]

        amt_col = [c for c in df.columns if "TOTAL AMOUNT" in c or "TOTAL" == c or "AMOUNT" == c][0]
        tax_col = [c for c in df.columns if "TDS" in c or "EXEMPTION" in c][0]
        
        # MBL/MAWB Tracking Column
        mbl_cols = [c for c in df.columns if "MAWB" in c or "MBL" in c or "B/L" in c]
        mbl_col = mbl_cols[0] if mbl_cols else None

        # Approval Status Column
        appr_cols = [c for c in df.columns if "APPROVAL STATUS" in c or "APPROVAL STTAUS" in c]
        if not appr_cols:
            appr_cols = [c for c in df.columns if "APPROVAL" in c]
        appr_col = appr_cols[0] if appr_cols else None

        fav_cols = [c for c in df.columns if "FAVOURING" in c]
        if not fav_cols: fav_cols = [c for c in df.columns if "IMPORTER" in c]
        if not fav_cols:
            remaining = [c for c in df.columns if c not in [amt_col, tax_col]]
            fav_col = remaining[0] if remaining else df.columns[0]
        else:
            fav_col = fav_cols[0]
    except Exception as e:
        return [{"status": "ERROR", "customer": "Format Error", "excel_amount": str(e)}]

    results = []
    certs = load_certificates()

    for _, row in df.iterrows():
        customer = str(row.get(fav_col, '')).strip().upper()
        if not customer or "FAVOURING" in customer or customer == "NAN": continue
        try:
            ex_total = float(str(row.get(amt_col, 0)).replace(',','').replace('₹','').strip())
        except: ex_total = 0.0

        excel_mbl = str(row.get(mbl_col, '')).strip().upper() if mbl_col else ""

        excel_approval_amt = None
        if appr_col:
            val = row.get(appr_col)
            try:
                if val and str(val).lower() != 'nan':
                    excel_approval_amt = float(str(val).replace(',','').replace('₹','').strip())
            except: pass

        tax_val = str(row.get(tax_col, '')).upper()
        is_exempt = any(k in tax_val for k in ["EXEMPTION", "EXEMTION", "EXEMPT", "0%", "NIL", "NO TDS"])

        cert_status, cert_msg, cert_valid = "NOT REQUIRED", "2% TDS Case", True
        if is_exempt:
            norm_cust = normalize_name(customer)
            found = None
            for c_name, c_data in certs.items():
                if normalize_name(c_name) in norm_cust or norm_cust in normalize_name(c_name):
                    found = c_data; break
            
            if found:
                exp = datetime.strptime(found['expiry_date'], '%Y-%m-%d')
                if exp >= datetime.today():
                    cert_status, cert_msg, cert_valid = "VERIFIED", f"Active ({found['expiry_date']})", True
                else:
                    cert_status, cert_msg, cert_valid = "EXPIRED", "Expired Cert", False
            else:
                cert_status, cert_msg, cert_valid = "MISSING", "No Exemption Cert", False

        found_inv = None
        
        # IMPROVED MATCHING: Priority to MBL/Tracking Numbers
        for inv in processed_invoices:
            if inv["used"]: continue
            
            tracking_match = False
            if excel_mbl and inv["tracking_nums"]:
                # Check if Excel MBL exists in PDF extraction
                if any(excel_mbl in t or t in excel_mbl for t in inv["tracking_nums"]):
                    tracking_match = True
                    print(f"🎯 Tracking Match Found: {excel_mbl}")

            amount_match = False
            calc_details = inv["calculation"]
            invoice_final_val = inv["total"]

            if not is_exempt:
                tds_amt = inv["subtotal"] * 0.02
                net_payable = inv["total_inr"] - tds_amt
                invoice_final_val = net_payable
                calc_details = f"{inv['total_inr']:.2f} (Total) - {tds_amt:.2f} (2% TDS on {inv['subtotal']:.2f}) = {net_payable:.2f}"
                compare_val = excel_approval_amt if excel_approval_amt is not None else ex_total
                
                if excel_approval_amt is None or abs(net_payable - compare_val) <= 15: # Slightly higher tolerance
                    amount_match = True
            else:
                if abs(inv["total"] - ex_total) <= 10:
                    amount_match = True

            # Matching Logic Priority:
            # 1. Tracking Match (Strongest)
            # 2. Tracking Match + Name
            # 3. Amount Match + Name (Fallback)
            
            final_target_match = False
            if tracking_match:
                final_target_match = True
            elif amount_match and (normalize_name(customer) in normalize_name(inv["text"]) or not inv["text"]):
                final_target_match = True

            if final_target_match:
                found_inv = inv
                found_inv["used"] = True
                found_inv["final_val"] = invoice_final_val
                found_inv["final_calc"] = calc_details
                break
        
        if not found_inv:
            for inv in processed_invoices:
                if not inv["used"]:
                    found_inv = inv
                    if not is_exempt:
                        tds_amt = inv["subtotal"] * 0.02
                        net_payable = inv["total_inr"] - tds_amt
                        found_inv["final_val"] = net_payable
                        found_inv["final_calc"] = f"{inv['total_inr']:.2f} (Total) - {tds_amt:.2f} (2% TDS on {inv['subtotal']:.2f}) = {net_payable:.2f}"
                    else:
                        found_inv["final_val"] = inv["total"] 
                        found_inv["final_calc"] = inv["calculation"]
                    break

        is_match = False
        if found_inv:
            comp = excel_approval_amt if (not is_exempt and excel_approval_amt is not None) else ex_total
            # STRICT RULE: Amount must match within tolerance for the checkbox/APPROVED status
            if abs(found_inv["final_val"] - comp) <= 15:
                is_match = True
            
            # Special Rule: If Excel Approval Amt is missing, we auto-match the calculated one if > 0
            if not is_exempt and excel_approval_amt is None and found_inv["final_val"] > 10:
                is_match = True

        status = "APPROVED" if is_match and cert_valid else "REJECTED"
        
        # UI Display Logic
        # For 2% TDS: Show TOTAL INR as invoice amount (not calculated net)
        if not is_exempt and found_inv:
            display_invoice_amt = clean_format(found_inv["total_inr"])
        else:
            display_invoice_amt = clean_format(found_inv["final_val"]) if found_inv else "Not Found"
        
        # Approval Status Amount (separate from Excel Amount)
        # Only applicable for 2% TDS cases
        if not is_exempt:
            if excel_approval_amt is None:
                approval_status_amt = "No Amount"
            else:
                approval_status_amt = clean_format(excel_approval_amt)
        else:
            approval_status_amt = None  # Don't show for EXEMPT cases
        
        results.append({
            "id": len(results) + 1,
            "customer": customer,
            "invoice_no": found_inv["filename"].replace('.pdf', '') if found_inv else "N/A",
            "excel_mbl": excel_mbl if excel_mbl else "N/A",
            "invoice_bl": ", ".join(found_inv.get("tracking_nums", [])) if found_inv and found_inv.get("tracking_nums") else "N/A",
            "excel_amount": clean_format(ex_total),
            "approval_status_amount": approval_status_amt,
            "invoice_amount": display_invoice_amt,
            "calculation": found_inv["final_calc"] if found_inv else "N/A",
            "invoice_match": is_match,
            "status": status,
            "cert_status": cert_status,
            "cert_msg": cert_msg,
            "exemption": "EXEMPT (No TDS)" if is_exempt else "2% TDS",
            "tax_audit": f"Verified at {datetime.now().strftime('%H:%M:%S')}"
        })
    return results

def background_fetcher():
    """Checks Zoho Mail every 10 seconds in the background"""
    while True:
        try:
            print("\n[Background] Running Fetcher...")
            # Run fetcher and SHOW output in terminal (removed capture_output=True)
            subprocess.run(["python", "zoho_fetcher.py"])
            
            # Process any PENDING jobs automatically
            pending = get_pending_jobs()
            for job in pending:
                print(f"Automated Processing for Job ID: {job['id']}")
                process_single_job(job['id'])
                
        except Exception as e:
            print(f"Background Fetcher Error: {e}")
        time.sleep(10)

def process_single_job(job_id):
    try:
        # Step 1: Update status to PROCESSING
        print(f"🔄 Job #{job_id}: Status -> PROCESSING")
        update_job_results(job_id, 'PROCESSING', {})
        
        # Step 2: Fetch Job Details
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("SELECT * FROM mail_jobs WHERE id = %s", (job_id,))
        job = cur.fetchone()
        
        if not job:
            cur.close()
            conn.close()
            return

        excel_path = job['excel_path']
        
        # Fetch invoice paths from the child table
        cur.execute("SELECT invoice_path FROM invoices_job WHERE job_id = %s", (job_id,))
        rows = cur.fetchall()
        invoice_paths = [r['invoice_path'] for r in rows]
        
        cur.close()
        conn.close()
        
        # Step 3: Run Actual Verification Logic
        # (Using the existing run_verification function)
        verification_results = run_verification(excel_path, invoice_paths)
        
        # Step 4: Determine Overall Status
        # If ANY row is REJECTED, the whole job is marked REJECTED (subject to your rule)
        # OR if at least one row is APPROVED, mark APPROVED?
        # Usually for 1-1 mapping, we check the first result.
        
        final_status = "NOT APPROVED"
        if verification_results and len(verification_results) > 0:
            # Check if all processed items are approved
            all_approved = all(r['status'] == 'APPROVED' for r in verification_results)
            if all_approved:
                final_status = "APPROVED"
            else:
                final_status = "NOT APPROVED" # or PARTIAL
        
        # Artificial delay to let user see "Processing" state
        time.sleep(8)
        
        # Step 5: Update Final Status
        print(f"✅ Job #{job_id}: Status -> {final_status}")
        update_job_results(job_id, final_status, {"details": verification_results})
        
    except Exception as e:
        print(f"❌ Error processing Job #{job_id}: {e}")
        update_job_results(job_id, 'ERROR', {"error": str(e)})

# Start background thread
bg_thread = threading.Thread(target=background_fetcher, daemon=True)
bg_thread.start()

# --- ROUTES ---

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    if data.get('username') == '4saccounts' and data.get('password') == '4s@123':
        session['user'] = '4saccounts'
        return jsonify({"status": "SUCCESS", "user": "4saccounts"})
    return jsonify({"status": "FAIL", "reason": "Invalid credentials"}), 401

@app.route('/logout', methods=['POST'])
def logout():
    session.pop('user', None)
    return jsonify({"status": "SUCCESS"})

@app.route('/check_auth', methods=['GET'])
def check_auth():
    if 'user' in session:
        return jsonify({"authenticated": True, "user": session['user']})
    return jsonify({"authenticated": False})

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/jobs')
def api_jobs():
    # Fetch jobs and merge with individual invoice manual statuses (split by dashboard/modal)
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("""
            SELECT j.*, STRING_AGG(i.invoice_no, ', ') as invoice_no 
            FROM mail_jobs j
            LEFT JOIN invoices_job i ON j.id = i.job_id
            GROUP BY j.id
            ORDER BY j.id DESC LIMIT 15;
        """)
        jobs = cur.fetchall()
        
        for j in jobs:
            if j['date']: j['date'] = j['date'].strftime('%Y-%m-%d')
            
            # Fetch individual invoice statuses for this job (both dashboard and modal versions)
            cur.execute("SELECT invoice_no, manual_status_dashboard, manual_status_modal FROM invoices_job WHERE job_id = %s", (j['id'],))
            inv_data = {row['invoice_no']: row for row in cur.fetchall()}
            
            # 1. Provide a single dashboard status for the main table (if multiple invoices, we take first or common. 
            #   User usually sees them as one row in Dashboard. Let's use first invoice's dashboard status)
            first_inv = j['invoice_no'].split(',')[0].strip() if j['invoice_no'] else None
            j['manual_status_dashboard'] = inv_data.get(first_inv, {}).get('manual_status_dashboard', 'Select') if first_inv else 'Select'

            # 2. Inject modal-specific manual statuses into results JSON
            try:
                res_data = json.loads(j['results']) if isinstance(j['results'], str) else j['results']
                if res_data and 'details' in res_data:
                    for d in res_data['details']:
                        # The modal status is now primarily kept in JSON for granularity
                        if 'manual_status_modal' not in d:
                            d['manual_status_modal'] = 'Select'
                j['results'] = res_data
            except: pass
            
        return jsonify(jobs)
    finally:
        cur.close()
        conn.close()

@app.route('/api/update_manual_status', methods=['POST'])
def api_update_status():
    from db_manager import update_manual_status
    data = request.json
    success = update_manual_status(
        target_type=data.get('type'), # 'dashboard' or 'modal'
        target_id=data.get('id'),     # job_id or item_index
        status_val=data.get('status'),
        job_id=data.get('job_id')
    )
    return jsonify({"status": "SUCCESS" if success else "ERROR"})

@app.route('/webhook/mail-job', methods=['POST'])
def n8n_webhook():
    try:
        customer = request.form.get('customer', 'Unknown')
        excel_file = request.files.get('excel')
        invoice_files = request.files.getlist('invoices')
        if not excel_file:
            return jsonify({"status": "ERROR", "reason": "No Excel file"}), 400
        job_id_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        job_path = os.path.join(UPLOAD_FOLDER, job_id_str)
        os.makedirs(job_path, exist_ok=True)
        excel_path = os.path.abspath(os.path.join(job_path, excel_file.filename))
        excel_file.save(excel_path)
        invoice_paths = []
        for f in invoice_files:
            p = os.path.abspath(os.path.join(job_path, f.filename))
            f.save(p)
            invoice_paths.append(p)
        job_id = add_job(excel_path, invoice_paths, customer)
        return jsonify({"status": "SUCCESS", "job_id": job_id})
    except Exception as e:
        return jsonify({"status": "ERROR", "reason": str(e)}), 500

@app.route('/process_job/<int:job_id>')
def process_job(job_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM mail_jobs WHERE id = %s", (job_id,))
        job = cur.fetchone()
        cur.close()
        conn.close()

        if not job:
            return jsonify({"status": "ERROR", "reason": "Job not found"})
        
        excel_path = job['excel_path']
        
        # Fetch invoice paths from child table
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT invoice_path FROM invoices_job WHERE job_id = %s", (job_id,))
        rows = cur.fetchall()
        invoice_list = [r['invoice_path'] for r in rows]
        cur.close()
        conn.close()
        
        results = run_verification(excel_path, invoice_list)
        update_job_results(job_id, 'PROCESSED', results)
        return jsonify({"results": results})
    except Exception as e:
        return jsonify({"status": "ERROR", "reason": str(e)})

@app.route('/process', methods=['POST'])
def process_manual():
    excel = request.files.get('excel')
    invoices = request.files.getlist('invoice')
    e_path = os.path.join(UPLOAD_FOLDER, excel.filename)
    excel.save(e_path)
    i_paths = []
    for f in invoices:
        p = os.path.join(UPLOAD_FOLDER, f.filename)
        f.save(p)
        i_paths.append(p)
    return jsonify({"results": run_verification(e_path, i_paths)})

@app.route('/upload_certificate', methods=['POST'])
def upload_cert():
    name = request.form.get('customer_name').strip().upper()
    expiry = request.form.get('expiry_date')
    file = request.files['certificate_file']
    filename = f"{name.replace(' ', '_')}_{expiry}.pdf"
    filepath = os.path.join(CERT_FOLDER, filename)
    file.save(filepath)
    certs = load_certificates()
    certs[name] = {"expiry_date": expiry, "filename": filename}
    save_certificates(certs)
    return jsonify({"status": "SUCCESS"})

@app.route('/delete_certificate', methods=['POST'])
def delete_cert():
    data = request.json
    name = data.get('name')
    certs = load_certificates()
    if name in certs:
        # Optionally remove the actual file
        try:
            os.remove(os.path.join(CERT_FOLDER, certs[name]['filename']))
        except: pass
        del certs[name]
        save_certificates(certs)
    return jsonify({"status": "SUCCESS"})

@app.route('/get_certificates')
def get_certs():
    return jsonify(load_certificates())

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=7000)
