import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import csv
import os
from windowsmodel import KurrentReader


def pdf_pages(path,dpi=150):
    """Render every page of a PDF as a PIL image (no external programs needed)."""
    import pypdfium2 as pdfium
    pdf=pdfium.PdfDocument(path)
    try:
        return [pdf[i].render(scale=dpi/72).to_pil().convert("RGB") for i in range(len(pdf))]
    finally:
        pdf.close()

# -------------------- LANGUAGE DATA --------------------
LANGUAGES = {
    "en": {
        "title": "Handwritten Text Recognition System",
        "file": "File",
        "open": "Open",
        "exit": "Exit",
        "help": "Help",
        "how": "How to Use",
        "documentation": "Documentation",
        "language": "Language",
        "input_doc": "Input Document",
        "upload": "Upload Document",
        "file_none": "File: None",
        "preview": "Image Preview",
        "status_idle": "Status: Idle",
        "start": "Start Transcription",
        "detected": "Detected Text Lines",
        "run_seg": "Run Segmentation",
        "rerun": "Re-run Segmentation",
        "output": "Transcribed Text",
        "export_txt": "Export as .txt",
        "export_csv": "Export as .csv",
        "copy": "Copy to Clipboard",
        "check": "Check Dictionary",
        "no_text": "There is no text yet.",
        "saved": "Status: File saved",
        "copied": "Status: Copied to clipboard",
        "unknown": "Status: Unknown words",
        "add_word": "Add to dictionary",
        "no_suggestions": "No suggestions",
        "viewer": "Document Viewer",
        "no_file": "No file",
        "upload_first": "Please upload a document first.",
        "seg_required": "Segmentation Required",
        "run_seg_first": "Please run segmentation first.",
        "ready": "Status: Ready to Transcribe",
        "transcribing": "Status: Transcribing...",
        "complete": "Status: Transcription Complete",
        "line": "Line",
        "help_title": "How to Use",
        "close": "Close"
    },

    "de": {
        "title": "Handschrift-Erkennungssystem",
        "file": "Datei",
        "open": "Öffnen",
        "exit": "Beenden",
        "help": "Hilfe",
        "how": "Anleitung",
        "documentation": "Dokumentation",
        "language": "Sprache",
        "input_doc": "Eingabedokument",
        "upload": "Dokument hochladen",
        "file_none": "Datei: Keine",
        "preview": "Vorschau",
        "status_idle": "Status: Bereit",
        "start": "Transkription starten",
        "detected": "Erkannte Textzeilen",
        "run_seg": "Segmentierung starten",
        "rerun": "Segmentierung neu starten",
        "output": "Transkribierter Text",
        "export_txt": "Als .txt exportieren",
        "export_csv": "Als .csv exportieren",
        "copy": "In Zwischenablage kopieren",
        "check": "Wörterbuch prüfen",
        "no_text": "Es gibt noch keinen Text.",
        "saved": "Status: Datei gespeichert",
        "copied": "Status: In Zwischenablage kopiert",
        "unknown": "Status: Unbekannte Wörter",
        "add_word": "Zum Wörterbuch hinzufügen",
        "no_suggestions": "Keine Vorschläge",
        "viewer": "Dokumentenanzeige",
        "no_file": "Keine Datei",
        "upload_first": "Bitte zuerst ein Dokument hochladen.",
        "seg_required": "Segmentierung erforderlich",
        "run_seg_first": "Bitte zuerst segmentieren.",
        "ready": "Status: Bereit zur Transkription",
        "transcribing": "Status: Transkription läuft...",
        "complete": "Status: Transkription abgeschlossen",
        "line": "Zeile",
        "help_title": "Anleitung",
        "close": "Schließen"
    }
}

# -------------------- MODEL SETUP --------------------
_reader = None

def get_reader():
    """Load the pretrained Kurrent model on first use."""
    global _reader
    if _reader is None:
        _reader = KurrentReader()
    return _reader

# -------------------- SEGMENTATION --------------------
def segment_document(file_path):
    """Returns a list of (page_image, line_segmentation) pairs."""
    reader=get_reader()
    if os.path.splitext(file_path)[1].lower()==".pdf":
        lines=[]
        for page in pdf_pages(file_path,dpi=200):
            lines+=reader.segment(page)
        return lines
    with Image.open(file_path) as img:
        img.load()
        return reader.segment(img,file_path)

def transcribe_lines(lines):
    reader=get_reader()
    return ["".join(reader.recognize(img,seg)) for img,seg in lines]

# -------------------- UI --------------------
class HandwritingRecognitionUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.lang="en"

        self.current_file=None
        self.preview_pages=[]
        self.segmented_lines=[]
        self.checker=None

        self._build_menu()
        self._build_layout()
        self.refresh_ui()

    def t(self,key):
        return LANGUAGES[self.lang].get(key,key)

    # ---------- MENU ----------
    def _build_menu(self):
        self.menubar = tk.Menu(self)

        # --- File menu ---
        self.file_menu = tk.Menu(self.menubar, tearoff=0)
        self.file_menu.add_command(label=self.t("open"), command=self.open_file)
        self.file_menu.add_separator()
        self.file_menu.add_command(label=self.t("exit"), command=self.destroy)

        # --- Help menu ---
        self.help_menu = tk.Menu(self.menubar, tearoff=0)
        self.help_menu.add_command(label=self.t("how"), command=self.show_help)
        self.help_menu.add_command(label=self.t("documentation"))

        # --- Language menu ---
        self.lang_menu = tk.Menu(self.menubar, tearoff=0)
        self.lang_menu.add_command(label="English", command=lambda: self.set_language("en"))
        self.lang_menu.add_command(label="Deutsch", command=lambda: self.set_language("de"))

        # --- Add to menubar ---
        self.menubar.add_cascade(label=self.t("file"), menu=self.file_menu)
        self.menubar.add_cascade(label=self.t("help"), menu=self.help_menu)
        self.menubar.add_cascade(label=self.t("language"), menu=self.lang_menu)

        self.config(menu=self.menubar)

    # ---------- LAYOUT ----------
    def _build_layout(self):

        # 1. INPUT - LEFT
        self.input_frame = ttk.LabelFrame(self)
        self.input_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

        self.upload_btn = ttk.Button(self.input_frame, command=self.open_file)
        self.upload_btn.pack(anchor="w", pady=5)

        self.file_label = ttk.Label(self.input_frame)
        self.file_label.pack(anchor="w")

        self.preview_label = ttk.Label(self.input_frame)
        self.preview_label.pack(expand=True, fill="both")
        self.preview_label.bind("<Button-1>", self.on_preview_click)

        # 2. SEGMENT - CENTER
        self.detected_frame = ttk.LabelFrame(self)
        self.detected_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        controls = ttk.Frame(self.detected_frame)
        controls.pack(anchor="w")

        self.seg_btn = ttk.Button(controls, command=self.run_segmentation)
        self.seg_btn.pack(side="left")

        self.lines_box = tk.Listbox(self.detected_frame)
        self.lines_box.pack(expand=True, fill="both")

        self.rerun_btn = ttk.Button(self.detected_frame, command=self.run_segmentation)
        self.rerun_btn.pack(side="bottom", before=self.lines_box)

        # 3. START / TRANSCRIBE - RIGHT
        self.center = ttk.Frame(self)
        self.center.grid(row=0, column=2, padx=10, pady=10, sticky="n")

        self.status_label = ttk.Label(self.center)
        self.status_label.pack(pady=20)

        self.start_btn = ttk.Button(
            self.center,
            command=self.start_transcription
        )
        self.start_btn.pack(fill="x")

        ttk.Progressbar(self.center, length=180).pack(pady=5)

        # BOTTOM - OUTPUT
        self.output_frame = ttk.LabelFrame(self)
        self.output_frame.grid(
            row=1, column=0, columnspan=3,
            padx=10, pady=10, sticky="nsew"
        )

        export = ttk.Frame(self.output_frame)
        export.pack(side="bottom", pady=5)

        self.text_box = tk.Text(self.output_frame, height=8)
        self.text_box.pack(expand=True, fill="both")

        self.txt_btn = ttk.Button(export, command=self.export_txt)
        self.txt_btn.pack(side="left", padx=5)

        self.csv_btn = ttk.Button(export, command=self.export_csv)
        self.csv_btn.pack(side="left", padx=5)

        self.copy_btn = ttk.Button(export, command=self.copy_text)
        self.copy_btn.pack(side="left", padx=5)

        self.check_btn = ttk.Button(export, command=self.check_dictionary)
        self.check_btn.pack(side="left", padx=5)

        self.text_box.tag_configure("unknown", background="#ffe58a")
        self.text_box.bind("<Button-3>", self.show_suggestions)

        # Make columns expandable
        for col in range(3):
            self.grid_columnconfigure(col, weight=1)

        self.grid_rowconfigure(0, weight=3)
        self.grid_rowconfigure(1, weight=2, minsize=170)

        # start with a window that fits on the screen
        width=min(1200,self.winfo_screenwidth()-60)
        height=min(850,self.winfo_screenheight()-120)
        self.geometry(f"{width}x{height}")

    # ---------- LANGUAGE SWITCH ----------
    def set_language(self,lang):
        self.lang=lang
        self.refresh_ui()

    def refresh_ui(self):
        # update title
        self.title(self.t("title"))

        # rebuild ONLY menu (menus must be rebuilt)
        self._build_menu()

        # update text-only widgets
        self.input_frame.config(text=self.t("input_doc"))
        self.upload_btn.config(text=self.t("upload"))

        if self.current_file:
            self.file_label.config(text=f"{self.t('file')}: {os.path.basename(self.current_file)}")
        else:
            self.file_label.config(text=self.t("file_none"))

        if not self.preview_label.cget("image"):
            self.preview_label.config(text=self.t("preview"))

        self.status_label.config(text=self.t("status_idle"))

        self.start_btn.config(text=self.t("start"))

        self.detected_frame.config(text=self.t("detected"))
        self.seg_btn.config(text=self.t("run_seg"))
        self.rerun_btn.config(text=self.t("rerun"))

        self.output_frame.config(text=self.t("output"))
        self.txt_btn.config(text=self.t("export_txt"))
        self.csv_btn.config(text=self.t("export_csv"))
        self.copy_btn.config(text=self.t("copy"))
        self.check_btn.config(text=self.t("check"))

    # ---------- FILE ----------
    def open_file(self):
        file=filedialog.askopenfilename(filetypes=[("Images","*.jpg *.png"),("PDF","*.pdf")])
        if not file:return
        self.current_file=file
        self.segmented_lines=[]
        self.lines_box.delete(0,tk.END)
        self.file_label.config(text=os.path.basename(file))
        self.load_preview(file)

    def load_preview(self,path):
        ext=os.path.splitext(path)[1].lower()
        if ext==".pdf":
            pages=pdf_pages(path,dpi=150)
            img=pages[0]
            self.preview_pages=pages
        else:
            img=Image.open(path)
            self.preview_pages=[img]

        img.thumbnail((400,400))
        self.tkimg=ImageTk.PhotoImage(img)
        self.preview_label.config(image=self.tkimg,text="")

    def on_preview_click(self,e):
        if not self.current_file:return
        v=tk.Toplevel(self)
        v.title(self.t("viewer"))
        for p in self.preview_pages:
            img=p.copy()
            img.thumbnail((700,900))
            tkimg=ImageTk.PhotoImage(img)
            l=ttk.Label(v,image=tkimg)
            l.image=tkimg
            l.pack(pady=10)

    # ---------- SEG ----------
    def run_segmentation(self):
        if not self.current_file:
            messagebox.showwarning(self.t("no_file"),self.t("upload_first"))
            return
        try:
            self.segmented_lines=segment_document(self.current_file)
        except Exception as e:
            messagebox.showerror(self.t("run_seg"),str(e))
            return
        self.lines_box.delete(0,tk.END)
        for i,_ in enumerate(self.segmented_lines):
            self.lines_box.insert(tk.END,f"{self.t('line')} {i+1}")
        self.status_label.config(text=self.t("ready"),foreground="green")

    # ---------- TRANSCRIBE ----------
    def start_transcription(self):
        if not self.segmented_lines:
            messagebox.showwarning(self.t("seg_required"),self.t("run_seg_first"))
            return
        self.text_box.delete("1.0",tk.END)
        self.status_label.config(text=self.t("transcribing"),foreground="blue")
        self.update_idletasks()

        try:
            results=transcribe_lines(self.segmented_lines)
        except Exception as e:
            self.status_label.config(text=self.t("status_idle"),foreground="red")
            messagebox.showerror(self.t("start"),str(e))
            return

        for line in results:
            self.text_box.insert(tk.END,line+"\n")

        self.status_label.config(text=self.t("complete"),foreground="green")

    # ---------- EXPORT ----------
    def get_text(self):
        """The text as shown, including any corrections. None if empty."""
        text=self.text_box.get("1.0","end-1c").rstrip("\n")
        if not text.strip():
            messagebox.showwarning(self.t("output"),self.t("no_text"))
            return None
        return text

    def ask_save_path(self,ext):
        name="transcription"
        if self.current_file:
            name=os.path.splitext(os.path.basename(self.current_file))[0]
        return filedialog.asksaveasfilename(
            defaultextension=ext,initialfile=name+ext,
            filetypes=[(ext[1:].upper(),"*"+ext)])

    def save_file(self,ext,write,encoding):
        text=self.get_text()
        if text is None:return
        path=self.ask_save_path(ext)
        if not path:return
        try:
            with open(path,"w",encoding=encoding,newline="") as f:
                write(f,text)
        except OSError as e:
            messagebox.showerror(self.t("output"),str(e))
            return
        self.status_label.config(text=self.t("saved"),foreground="green")

    def export_txt(self):
        self.save_file(".txt",lambda f,text:f.write(text.replace("\n",os.linesep)+os.linesep),"utf-8")

    def export_csv(self):
        def write(f,text):
            writer=csv.writer(f)
            writer.writerow([self.t("line"),"Text"])
            writer.writerows(enumerate(text.split("\n"),1))
        # utf-8-sig lets Excel show ä, ö, ü and ſ correctly
        self.save_file(".csv",write,"utf-8-sig")

    def copy_text(self):
        text=self.get_text()
        if text is None:return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()
        self.status_label.config(text=self.t("copied"),foreground="green")

    # ---------- DICTIONARY ----------
    def check_dictionary(self):
        try:
            if self.checker is None:
                from wordcheck import WordChecker
                self.checker=WordChecker()
        except Exception as e:
            messagebox.showerror(self.t("check"),str(e))
            return
        self.text_box.tag_remove("unknown","1.0",tk.END)
        found=self.checker.unknown_words(self.text_box.get("1.0","end-1c"))
        for start,end,_ in found:
            self.text_box.tag_add("unknown",f"1.0+{start}c",f"1.0+{end}c")
        self.status_label.config(text=f"{self.t('unknown')}: {len(found)}",foreground="black")

    def show_suggestions(self,e):
        index=self.text_box.index(f"@{e.x},{e.y}")
        if "unknown" not in self.text_box.tag_names(index):return
        start,end=self.text_box.tag_prevrange("unknown",f"{index}+1c")
        word=self.text_box.get(start,end)

        def replace(new):
            self.text_box.delete(start,end)
            self.text_box.insert(start,new)

        def add():
            self.checker.add(word)
            self.check_dictionary()

        menu=tk.Menu(self,tearoff=0)
        options=self.checker.suggestions(word)
        for option in options:
            menu.add_command(label=option,command=lambda o=option:replace(o))
        if not options:
            menu.add_command(label=self.t("no_suggestions"),state="disabled")
        menu.add_separator()
        menu.add_command(label=self.t("add_word"),command=add)
        menu.tk_popup(e.x_root,e.y_root)

    # ---------- HELP ----------
    def show_help(self):
        win=tk.Toplevel(self)
        win.title(self.t("help_title"))
        t=tk.Text(win,wrap="word")
        t.pack(expand=True,fill="both")

        if self.lang=="en":
            text=("1. Upload document\n"
                  "2. Click preview to enlarge\n"
                  "3. Run segmentation\n"
                  "4. Start transcription")
        else:
            text=("1. Dokument hochladen\n"
                  "2. Vorschau anklicken\n"
                  "3. Segmentieren\n"
                  "4. Transkription starten")

        t.insert("1.0",text)
        t.config(state="disabled")
        ttk.Button(win,text=self.t("close"),command=win.destroy).pack()

# -------------------- RUN --------------------
if __name__=="__main__":
    app=HandwritingRecognitionUI()
    app.mainloop()