from pathlib import Path
import shutil
import subprocess


def export_html_to_pdf(html_path, pdf_path):
    html_path = Path(html_path).resolve()
    pdf_path = Path(pdf_path).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    wkhtmltopdf = shutil.which("wkhtmltopdf")

    if not wkhtmltopdf:
        print("wkhtmltopdf was not found; skipping PDF export.")
        return False

    command = [
        wkhtmltopdf,
        "--enable-local-file-access",
        str(html_path),
        str(pdf_path),
    ]

    completed = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=120,
    )

    if completed.stdout.strip():
        print("PDF stdout:", completed.stdout.strip())

    if completed.stderr.strip():
        print("PDF stderr:", completed.stderr.strip())

    if completed.returncode != 0:
        print("PDF export failed with return code:", completed.returncode)
        return False

    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        print("PDF export failed: output file missing or empty.")
        return False

    print(f"PDF created: {pdf_path} ({pdf_path.stat().st_size} bytes)")
    return True
