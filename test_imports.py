import importlib, sys

packages = [
    "flask", "mysql.connector", "sqlalchemy", "pandas", "nltk",
    "spacy", "sklearn", "docx", "PyPDF2"
]

for p in packages:
    try:
        importlib.import_module(p)
        print(f"{p}: OK")
    except Exception as e:
        print(f"{p}: ERROR -> {e}")
        sys.exit(1)
