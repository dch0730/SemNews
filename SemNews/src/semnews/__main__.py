import sys

if __name__ == "__main__":
    if len(sys.argv) == 1:
        from semnews.gui import start_gui
        start_gui()
    else:
        from semnews.cli import main
        main()
