# MeetingFlow verification

Start the existing services and run the speech setup script documented in the project README. All inference is local. Store the Windows speech-synthesized development fixture at `test-output/part-05/fixtures/english.wav` in 16 kHz mono PCM. The exact text is in `scripts/benchmarks/part_05_speech.py`. The FLEURS probe uses the Hindi test archive prefix and test TSV from upstream revision `86d16aee3bf3cff25a23a354882b8e36a721f9b1`. Place those inputs as `hindi-test-prefix.gz` and `hindi-test.tsv` in the fixture directory. The harness reads only the first WAV member, converts it to PCM and joins it to the English fixture for a synthetic language-switch probe.

```powershell
backend/.venv/Scripts/python.exe scripts/benchmarks/part_05_speech.py
backend/.venv/Scripts/python.exe scripts/benchmarks/part_05_speech.py --with-vad
backend/.venv/Scripts/python.exe benchmarks/meetings/run.py
backend/.venv/Scripts/python.exe -m benchmarks.meetings.restart
python frontend/tests/part_05_browser.py
```

The plain comparison requires both Whisper model files. Reported WER uses Unicode letter, mark and number tokens after punctuation and case normalization. Candidate selection used the speech probes. The extraction harness separately checks independent synthetic text and compares clean-reference input with development ASR output. It saves raw results under `test-output/part-05`.
