const fileInputs = {
    excel: document.getElementById('file-excel'),
    invoice: document.getElementById('file-invoice')
};

const nameLabels = {
    excel: document.getElementById('name-excel'),
    invoice: document.getElementById('name-invoice')
};

const previewBtns = {
    excel: document.getElementById('preview-btn-excel'),
    invoice: document.getElementById('preview-btn-invoice')
};

const processBtn = document.getElementById('process-btn');
const resultsSection = document.getElementById('results');
const previewModal = document.getElementById('preview-modal');
const modalBody = document.getElementById('modal-body');
const modalTitle = document.getElementById('modal-title');

let filesUploaded = {
    excel: false,
    invoice: false
};

// Event Listeners for file inputs
Object.keys(fileInputs).forEach(key => {
    fileInputs[key].addEventListener('change', (e) => {
        const count = e.target.files.length;
        if (count > 0) {
            if (count === 1) {
                nameLabels[key].textContent = "✓ " + e.target.files[0].name;
                previewBtns[key].textContent = "View Document";
            } else {
                nameLabels[key].textContent = `✓ ${count} files selected`;
                previewBtns[key].textContent = "View Documents";
            }
            nameLabels[key].classList.add('visible');
            previewBtns[key].classList.add('visible');
            filesUploaded[key] = true;
            checkAllUploaded();
        }
    });
});

function checkAllUploaded() {
    if (filesUploaded.excel && filesUploaded.invoice) {
        processBtn.classList.add('active');
        processBtn.disabled = false;
    }
}

function openPreview(type) {
    const files = fileInputs[type].files;
    if (files.length === 0) return;

    modalTitle.textContent = (files.length === 1) ? "Viewing: " + files[0].name : `Viewing ${files.length} documents`;
    modalBody.innerHTML = '';

    Array.from(files).forEach((file, index) => {
        const itemContainer = document.createElement('div');
        itemContainer.style.marginBottom = "30px";
        itemContainer.style.width = "100%";
        itemContainer.style.textAlign = "center";

        if (files.length > 1) {
            const label = document.createElement('p');
            label.textContent = `File ${index + 1}: ${file.name}`;
            label.style.fontWeight = "bold";
            label.style.marginBottom = "10px";
            itemContainer.appendChild(label);
        }

        if (file.type.startsWith('image/')) {
            const img = document.createElement('img');
            img.src = URL.createObjectURL(file);
            img.style.maxWidth = "100%";
            itemContainer.appendChild(img);
        } else if (file.type === 'application/pdf') {
            const iframe = document.createElement('iframe');
            iframe.src = URL.createObjectURL(file);
            iframe.width = "100%";
            iframe.height = "500px";
            itemContainer.appendChild(iframe);
        } else {
            const msg = document.createElement('p');
            msg.textContent = `Preview for ${file.name} is ready for processing.`;
            itemContainer.appendChild(msg);
        }
        modalBody.appendChild(itemContainer);
    });

    previewModal.classList.add('visible');
}

function closePreview() {
    previewModal.classList.remove('visible');
}

processBtn.addEventListener('click', async () => {
    resultsSection.classList.remove('hidden');
    resultsSection.innerHTML = `
        <div class="result-card">
            <h3>Analyzing Documents...</h3>
        </div>
    `;

    const formData = new FormData();
    formData.append('excel', fileInputs.excel.files[0]);
    Array.from(fileInputs.invoice.files).forEach(file => formData.append('invoice', file));

    try {
        const response = await fetch('/process', { method: 'POST', body: formData });
        const data = await response.json();
        displayResults(data);
    } catch (error) {
        console.error('Error:', error);
    }
});

function displayResults(data) {
    if (data.status === 'ERROR') {
        resultsSection.innerHTML = `<div class="result-card"><h3 style="color: var(--error);">Analysis Error</h3><p>${data.reason}</p></div>`;
        return;
    }

    const allApproved = data.results.every(res => res.status === 'APPROVED');
    const overallStatus = allApproved ? 'APPROVED' : 'NOT APPROVED';
    const overallColor = allApproved ? 'var(--success)' : 'var(--error)';
    const overallBg = allApproved ? '#ecfdf5' : '#fff1f2';

    let resultsHTML = `
        <div style="text-align:center; margin-bottom: 2.5rem; padding: 2rem; background: ${overallBg}; border: 3px solid ${overallColor}; border-radius: 20px;">
            <div style="font-size: 1.2rem; font-weight: 700; color: ${overallColor}; text-transform: uppercase;">Verdict</div>
            <h1 style="font-size: 3.5rem; margin: 0; color: ${overallColor}; font-weight: 900;">${overallStatus}</h1>
        </div>
    `;

    data.results.forEach(res => {
        const isApproved = res.status === 'APPROVED';
        const cardColor = isApproved ? 'var(--success)' : 'var(--error)';

        resultsHTML += `
            <div class="result-card" style="border-left: 5px solid ${cardColor}; margin-bottom: 1rem; text-align: left; background: white; padding: 1.5rem; border-radius: 12px; border: 1px solid #e2e8f0;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <h3 style="margin:0; font-size: 1rem; color:var(--text-muted);">SHIPMENT #${res.id}</h3>
                    <div style="font-weight: 700; color: ${cardColor};">${res.status} ${isApproved ? '✓' : '✗'}</div>
                </div>
                <div style="margin-top: 10px;">
                    <div onclick="this.nextElementSibling.classList.toggle('hidden')" style="cursor:pointer; display:flex; justify-content:space-between; padding: 8px 0; border-bottom: 1px solid #f1f5f9;">
                        <span>Excel Gross (Click to view)</span>
                        <strong>₹${res.excel_amount}</strong>
                    </div>
                    <div class="hidden" style="padding: 10px; background: #f8fafc; font-size: 0.8rem; color: #64748b;">Source: Importer Sheet Calculation</div>

                    <div onclick="this.nextElementSibling.classList.toggle('hidden')" style="cursor:pointer; display:flex; justify-content:space-between; padding: 8px 0;">
                        <span>Invoice Amount (Click to view)</span>
                        <strong>₹${res.invoice_amount}</strong>
                    </div>
                    <div class="hidden" style="padding: 10px; background: #f8fafc; font-size: 0.8rem; color: #64748b;">Components Found: ${res.invoice_amount}</div>
                </div>
            </div>
        `;
    });

    resultsSection.innerHTML = resultsHTML;
    resultsSection.scrollIntoView({ behavior: 'smooth' });
}

async function checkForMail() {
    const list = document.getElementById('mail-job-list');
    list.innerHTML = '<p style="text-align:center;">Checking Outlook...</p>';
    try {
        const res = await fetch('/check_mail');
        const data = await res.json();
        if (data.status === 'SUCCESS') {
            list.innerHTML = '';
            data.jobs.forEach(job => {
                const item = document.createElement('div');
                item.style.cssText = "padding: 12px; background: white; border: 1px solid #e2e8f0; border-radius: 10px; margin-top: 8px; display: flex; justify-content: space-between; align-items: center;";
                item.innerHTML = `<div><strong>${job.customer_name}</strong><br><small>${job.received_at}</small></div>
                <button onclick="processMailJob('${job.id}')" style="background:var(--primary); color:white; border:none; padding: 5px 15px; border-radius: 5px; cursor:pointer;">Process</button>`;
                list.appendChild(item);
            });
        }
    } catch (e) {
        list.innerHTML = '<p>Error checking mail.</p>';
    }
}

async function processMailJob(jobId) {
    resultsSection.classList.remove('hidden');
    resultsSection.innerHTML = `<div class="result-card"><h3>Processing Job #${jobId}...</h3></div>`;
    try {
        const res = await fetch(`/process_job/${jobId}`);
        const data = await res.json();
        displayResults(data);
        checkForMail();
    } catch (e) {
        alert("Processing failed");
    }
}

const uploadCertificate = async () => {
    const name = document.getElementById('cert-name').value;
    const expiry = document.getElementById('cert-expiry').value;
    const file = document.getElementById('cert-file').files[0];
    if (!name || !expiry || !file) return alert("Fill all fields");
    const fd = new FormData();
    fd.append('customer_name', name); fd.append('expiry_date', expiry); fd.append('certificate_file', file);
    const res = await fetch('/upload_certificate', { method: 'POST', body: fd });
    if (res.ok) { alert('Saved!'); loadCertificates(); }
};

const loadCertificates = async () => {
    const res = await fetch('/get_certificates');
    const certs = await res.json();
    const list = document.getElementById('cert-list');
    list.innerHTML = '';
    Object.entries(certs).forEach(([name, data]) => {
        const tag = document.createElement('div');
        tag.className = 'cert-tag';
        tag.innerHTML = `<strong>${name}</strong> <small>Exp: ${data.expiry_date}</small>`;
        list.appendChild(tag);
    });
};

window.onload = () => { loadCertificates(); checkForMail(); };
