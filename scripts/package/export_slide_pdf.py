"""Create the static eight-slide PDF from reviewed live-deck PNG renders."""
import argparse
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
ROOT=Path(__file__).resolve().parents[2]
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--slides-dir',type=Path,required=True);a=p.parse_args()
    out=ROOT/'output/pdf/South Sudan Research Presentation.pdf'
    c=canvas.Canvas(str(out),pagesize=(960,540));c.setTitle('Environmental Indicators and Conflict Prediction in South Sudan');c.setAuthor('Abyad Zaman')
    for i in range(1,9):
        image=a.slides_dir/f'slide-{i}.png'
        if not image.exists():raise FileNotFoundError(image)
        c.drawImage(ImageReader(str(image)),0,0,width=960,height=540);c.showPage()
    c.save();print(out)
