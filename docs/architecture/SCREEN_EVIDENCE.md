# Screen evidence

A frame describes its raster dimensions, OCR language, per-line regions and elapsed time. Each region carries an identifier, recognized text, pixel-space rectangle, and Tesseract confidence. Confidence indicates engine uncertainty. The inspector converts boxes to percentages of the preview and shows the same lines in a keyboard-operable list.

Questions bind to exactly one current frame. The backend selects bounded candidates using explicit query terms and filters familiar instruction-injection text. Local Qwen chooses IDs from the candidate set. The application validates each returned ID, assembles the excerpt, and abstains when the evidence is missing. Selecting a different image or frame removes the previous boxes and guidance.
