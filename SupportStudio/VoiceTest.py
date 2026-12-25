"""Choose a recording and measure the actual local CTC model."""
from tkinter import Tk,filedialog,simpledialog,messagebox
import train_cpu as m
import torch
from pathlib import Path
import sys
def test(file,reference):
    model=m.Net()
    model.load_state_dict(torch.load(m.out/'ctc.pt',map_location='cpu',weights_only=True))
    model.eval()
    with torch.no_grad():out=m.decode(model(m.feature(file)[None])[:,0])
    ref=m.clean(reference)
    if not ref:raise ValueError('Enter an Urdu transcript.')
    return f'Reference\n{ref}\n\nRecognized\n{out or "(empty)"}\n\nWord error rate {m.distance(ref.split(),out.split())/len(ref.split()):.1%}\nCharacter error rate {m.distance(ref,out)/len(ref):.1%}'
if __name__=='__main__':
    ui=Tk();ui.withdraw()
    f=filedialog.askopenfilename(title='Select a short Urdu recording',filetypes=[('Audio','*.wav *.mp3 *.flac')])
    if f:
        ref=simpledialog.askstring('LughaCare | Speech lab','Type exactly what the speaker said in Urdu script')
        if ref:
            try:messagebox.showinfo('CTC baseline · '+m.out.name,test(f,ref))
            except Exception as e:messagebox.showerror('Cannot score this recording',str(e))
    ui.destroy()
