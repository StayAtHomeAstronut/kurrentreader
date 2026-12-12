"""Entry point of the installed app."""
import multiprocessing
import os
import sys
import traceback


def selftest(paths):
    """KurrentReader.exe --selftest image_or_pdf ...  (checks every part of the app)"""
    import windowsmodel
    import wordcheck
    import ui

    print("window:", end=" ")
    window = ui.HandwritingRecognitionUI()
    window.update()
    window.destroy()
    print("ok")

    checker = wordcheck.WordChecker()
    print("dictionary:", [w for _, _, w in checker.unknown_words("Senat Hauſ xqzvt")])

    for path in paths:
        lines = ui.segment_document(path)
        print(f"{path}: {len(lines)} lines")
        for text in ui.transcribe_lines(lines)[:6]:
            print("   ", text)
    print("SELFTEST DONE")


def main():
    multiprocessing.freeze_support()

    from appdata import user_data_dir
    log_path = os.path.join(user_data_dir(), "log.txt")

    # The installed app has no console: send anything printed to a log file
    log = open(log_path, "a", encoding="utf-8", buffering=1)
    if sys.stdout is None or getattr(sys, "frozen", False):
        sys.stdout = log
    if sys.stderr is None or getattr(sys, "frozen", False):
        sys.stderr = log

    try:
        if "--selftest" in sys.argv:
            selftest(sys.argv[sys.argv.index("--selftest") + 1:])
            return
        import ui
        ui.HandwritingRecognitionUI().mainloop()
    except Exception:
        traceback.print_exc()
        if "--selftest" in sys.argv:
            sys.exit(1)
        try:
            import tkinter
            from tkinter import messagebox
            root = tkinter.Tk()
            root.withdraw()
            messagebox.showerror("Kurrent Reader",
                                 "The app could not start.\n\nDetails were saved to:\n" + log_path)
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
