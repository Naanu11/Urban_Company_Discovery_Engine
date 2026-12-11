import glob, re, subprocess
from pathlib import Path
from .schema import make_doc


def pages_of(path):
    try:
        from pypdf import PdfReader
        return [(p.extract_text() or "") for p in PdfReader(path).pages]
    except Exception:
        txt = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
        return txt.split("\f")


def doc_date(name):
    m = re.search(r"URBANCO_(\d{2})(\d{2})(\d{4})\d{6}", name)
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None


def fetch(cfg, limit=None, log=print):
    """Company voice (shareholder letters, call transcripts). Kept as its own evidence layer."""
    cc, out = cfg["company_docs"], []
    for f in sorted(glob.glob(f"{cc['folder']}/*.pdf")):
        name = Path(f).name
        for pno, txt in enumerate(pages_of(f), 1):
            buf, k = "", 0
            for para in re.split(r"\n\s*\n", txt):
                para = re.sub(r"\s+", " ", para).strip()
                if not para: continue
                buf = (buf + " " + para).strip()
                if len(buf) >= cc["chunk_chars"]:
                    out.append(make_doc("company_doc", f"{name}:{pno}:{k}", buf, source_type="company_voice", layer="company", title=name,
                                        date=doc_date(name), url=f"{name}#page={pno}", language="en")); buf, k = "", k + 1
            if len(buf.split()) >= 40:
                out.append(make_doc("company_doc", f"{name}:{pno}:{k}", buf, source_type="company_voice", layer="company", title=name,
                                    date=doc_date(name), url=f"{name}#page={pno}", language="en"))
        log(f"company_docs: {name} done")
    log(f"company_docs: {len(out)} chunks (download the PDFs listed in config.yaml into {cc['folder']} first)")
    return out
