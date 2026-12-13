"""Verify the archived Quarto build and stage the reader website for GitHub Pages."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,zipfile
archive=Path("MLDS-Companion-1.0.0.zip")
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
if digest!="d632292dd7eed2f34a349309bbd862d6433e00c363f979fb0a8aa2eae6f09003":
    sys.exit("Archive changed. Check the edition before redeploying.")
root=Path("edition")
with zipfile.ZipFile(archive) as zipped:
    for line in zipped.read("SHA256SUMS.txt").decode().splitlines():
        sha,name=line.split("  ",1)
        if hashlib.sha256(zipped.read(name)).hexdigest()!=sha:
            sys.exit("Member checksum failure")
    zipped.extractall(root)
subprocess.run([sys.executable,"scripts/check.py","docs"],cwd=root,check=True)
subprocess.run([sys.executable,"verify.py"],cwd=root/"companion",check=True)
web=root/"docs"
citation=web/"assets/files/CITATION.cff"
citation.write_bytes(Path("CITATION.cff").read_bytes())
record=Path("zenodo.json")
if record.exists():
    data=json.loads(record.read_text())
    doi=data["version_doi"]
    if data["sha256"]!=digest or not re.fullmatch(r"10\.5281/zenodo\.[0-9]+",doi):sys.exit("Check the registered DOI and the archive fingerprint")
    link="https://doi.org/"+doi
    replace="A Zenodo DOI will appear here after the archive is published and verified."
    for path in (web/"cite.html",root/"website/cite.qmd"):
        body=path.read_text()
        if replace not in body:sys.exit("Citation text changed")
        path.write_text(body.replace(replace,f'<a href="{link}">Zenodo archive for version 1.0.0 · {doi}</a>'))
    bib=web/"assets/files/companion.bib"
    bib.write_text(bib.read_text().replace("@software{Essilfie_MLDS_1_0_0,", "@software{Essilfie_MLDS_1_0_0,\n  doi = {"+doi+"},"))
    if "doi:" not in citation.read_text():
        with citation.open("a") as f:f.write(f'doi: "{doi}"\n')
    concept=data["concept_doi"]
    if not re.fullmatch(r"10\.5281/zenodo\.[0-9]+",concept):sys.exit("Invalid concept DOI")
    import shutil
    shutil.copyfile("MLDS-GitHub-Pages-QR.png",web/"assets/files/MLDS-GitHub-Pages-QR.png")
    for path in web.glob("*.html"):
        body=path.read_text()
        if path.name=="cite.html":
            body=body.replace('MetricScholar Press Ltd.</p><div class="links">',f'MetricScholar Press Ltd. <a href="{link}">{link}</a></p><div class="links">')
            body=body.replace('<section id="rights">',f'<section id="versions"><h2>All versions</h2><p>Use <a href="https://doi.org/{concept}">{concept}</a> for the latest release. For a paper, lecture or replication, cite the specific version you used.</p><p><a href="https://github.com/FelixLarry7/machine-learning-for-data-science">Source repository on GitHub</a></p></section><section id="rights">')
        if path.name=="downloads.html":
            body=body.replace('<h3>Verify the download</h3>', f'<h3>Read the entire site offline</h3><p>Download the <a href="{link}">complete Quarto companion from Zenodo</a> (16.12 MB), extract it and open <code>docs/index.html</code>. The archive preserves the original first-edition site. Use the <a href="cite.html">live citation</a> for its registered DOI.</p><p><a href="assets/files/MLDS-GitHub-Pages-QR.png" download>Download the reader website QR code</a></p><h3>Verify the download</h3>')
        body=body.replace('<a href="#content">Back to top</a>', f'<a href="https://github.com/FelixLarry7/machine-learning-for-data-science">GitHub</a><a href="{link}">Zenodo</a><a href="#content">Back to top</a>')
        path.write_text(body)
subprocess.run([sys.executable,"scripts/check.py","docs"],cwd=root,check=True)
