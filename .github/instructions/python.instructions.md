---
applyTo: "apps/backend/**/*.py,services/**/*.py"
---
Read docs/architecture/dependency-rules.md. Reach another module through its `public.py` only.
Type every boundary. Inject the clock, the id generator and the clients.
Never call a model, render a PDF or run OCR inside an open transaction.
