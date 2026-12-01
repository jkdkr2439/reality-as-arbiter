"""Build the PDF: python paper/build.py  (Markdown -> HTML with print CSS -> PDF by headless Chrome)."""
import re, subprocess, sys
from pathlib import Path
import markdown

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'Reality_as_Arbiter.md'; HTML = ROOT / 'Reality_as_Arbiter.html'; PDF = ROOT / 'Reality_as_Arbiter.pdf'
CHROME = [r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe']

CSS = r"""
@page { size: A4; margin: 20mm 19mm 22mm 19mm;
  @bottom-center { content: counter(page); font-family: 'Cambria', 'Georgia', serif; font-size: 9pt; color: #555; } }
@page :first { @bottom-center { content: none; } }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: 'Cambria', 'Georgia', 'Times New Roman', serif; font-size: 10.4pt; line-height: 1.45; color: #1a1a1a;
       text-align: justify; hyphens: auto; margin: 0; }
.title { text-align: center; margin: 10mm 0 6mm; }
.title h1 { font-size: 20pt; line-height: 1.22; margin: 0 0 6mm; font-weight: 700; text-align: center; }
.title .author { font-size: 12.5pt; font-variant: small-caps; letter-spacing: .03em; }
.title .role { font-size: 10.5pt; font-style: italic; color: #444; margin-top: 1mm; }
.title .date { font-size: 9.5pt; color: #666; margin-top: 2mm; }
.abstract { margin: 6mm 9mm 4mm; padding: 4mm 6mm; border-top: 1.2px solid #222; border-bottom: 1.2px solid #222;
            font-size: 9.6pt; line-height: 1.4; }
.abstract h2 { font-size: 10.5pt; text-align: center; text-transform: uppercase; letter-spacing: .12em; margin: 0 0 2mm; border: none; }
.abstract ol { padding-left: 5mm; margin: 2mm 0 0; } .abstract li { margin: 1mm 0; }
h2 { font-size: 13.2pt; margin: 8mm 0 2.5mm; padding-bottom: 1mm; border-bottom: .6px solid #999; page-break-after: avoid; }
h3 { font-size: 11pt; margin: 5mm 0 1.5mm; page-break-after: avoid; }
h2.part { page-break-before: always; }
p { margin: 1.6mm 0; orphans: 3; widows: 3; }
ul, ol { margin: 1.5mm 0; padding-left: 6mm; } li { margin: .6mm 0; }
code { font-family: 'Consolas', 'Courier New', monospace; font-size: 8.8pt; background: #f3f3f1; padding: 0 1px; }
pre { background: #f6f6f3; border-left: 2px solid #999; padding: 2mm 3mm; font-size: 8.4pt; line-height: 1.3;
      white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; }
table { border-collapse: collapse; margin: 3mm auto; font-size: 8.6pt; line-height: 1.3; page-break-inside: avoid;
        border-top: 1.3px solid #111; border-bottom: 1.3px solid #111; max-width: 100%; text-align: left; }
th { border-bottom: .7px solid #111; padding: 1.2mm 2.2mm; font-weight: 700; vertical-align: bottom; }
td { padding: .9mm 2.2mm; vertical-align: top; }
tbody tr:nth-child(even) td { background: #f7f7f5; }
figure { margin: 4mm 0; page-break-inside: avoid; text-align: center; }
figure img { width: 100%; }
figcaption { font-size: 8.9pt; line-height: 1.35; text-align: justify; margin: 1.5mm 4mm 0; color: #222; }
figcaption b { font-weight: 700; }
hr { display: none; }
strong { font-weight: 700; }
"""


def main():
    md = SRC.read_text(encoding='utf-8')
    m = re.match(r'# (.+?)\n\n\*\*(.+?)\*\* — (.+?)\n', md)
    title, author, role = m.group(1), m.group(2), m.group(3)
    body = md[m.end():]
    a0 = body.index('## Abstract'); a1 = body.index('\n## 1.')
    abstract, rest = body[a0:a1], body[a1:]
    ext = ['tables', 'fenced_code', 'sane_lists']
    h_abs = markdown.markdown(abstract, extensions=ext); h_rest = markdown.markdown(rest, extensions=ext)
    # figures: <p><img></p> + <p><em>Figure N. ...</em></p> -> <figure>
    def fig(alt, src, cap):
        svg = src.replace('.png', '.svg')
        if (ROOT / svg).exists(): src = svg
        cap = re.sub(r'^(Figure \d+\.)', r'<b>\1</b>', cap)
        return f'<figure><img src="{src}" alt="{alt}"><figcaption>{cap}</figcaption></figure>'
    h_rest = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>\s*<p><em>(.+?)</em></p>',
                    lambda mm: fig(mm.group(1), mm.group(2), mm.group(3)), h_rest, flags=re.S)
    h_rest = re.sub(r'<h2>(\d+\. Part [IVXL]+ — )', r'<h2 class="part">\1', h_rest)
    h_rest = re.sub(r'<h2>(Appendix A\.)', r'<h2 class="part">\1', h_rest)
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><style>{CSS}</style></head><body>
<div class="title"><h1>{title}</h1><div class="author">{author}</div><div class="role">{role}</div><div class="date">December 2026</div></div>
<div class="abstract">{h_abs}</div>
{h_rest}
</body></html>"""
    HTML.write_text(html, encoding='utf-8')
    exe = next(p for p in CHROME if Path(p).exists())
    subprocess.run([exe, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--run-all-compositor-stages-before-draw',
                    '--virtual-time-budget=20000', f'--print-to-pdf={PDF}', HTML.as_uri()], check=True, capture_output=True)
    print('wrote', PDF, PDF.stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
