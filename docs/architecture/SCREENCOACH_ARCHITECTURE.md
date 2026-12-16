# ScreenCoach architecture

ScreenCoach accepts user-selected PNG, JPEG and WebP screenshots, pasted images, or a frame copied manually from a browser-selected shared source. The browser runs crop and solid redaction on the pixel buffer before submission. Upload and sharing require explicit actions. The app checks the current sharing track and compares encoded frame hashes to avoid replacing an unchanged manual capture.

The API holds one OCR result per short-lived session. Each new frame gets an opaque identifier. Guidance requests include that identifier. The pinned local Qwen model selects evidence IDs from relevant OCR lines. A deterministic explanation uses the verified region text. Screenshot processing and guidance publish activity through the existing workspace feed.

Client navigation stops owned tracks and clears session evidence. The backend expiry timer releases abandoned results. Screen evidence is temporary. Scanned document evidence is retained only through the user's Document Intelligence import. [Evidence](SCREEN_EVIDENCE.md) · [Privacy](../security/SCREEN_PRIVACY.md)
