# Local speech model comparison

The English development fixture is original text rendered by the workstation's installed Microsoft David voice at 16 kHz. The Hindi diagnostic uses `test/10011266027513218401.wav` from Google FLEURS Hindi test data, revision `86d16aee3bf3cff25a23a354882b8e36a721f9b1`, CC BY 4.0. A bounded 2 MiB range of the archive and its 473,366-byte TSV provided the source and label. Only the first complete WAV member was read and converted from float PCM. The mixed-language probe is a splice of those two clips. It does not represent natural Hinglish conversation. [Google FLEURS dataset](https://huggingface.co/datasets/google/fleurs)

| Probe | Base Q8_0 WER | Small Q5_1 WER | Base wall | Small wall |
| --- | ---: | ---: | ---: | ---: |
| English development, 8.62 s | 20.0% | 10.0% | 1.87 s | 5.05 s |
| Hindi FLEURS, 9.12 s | 112.5% | 58.3% | 2.08 s | 7.14 s |
| English–Hindi splice, 17.98 s | 63.6% | 63.6% | 2.56 s | 8.85 s |

Both models withheld text on digital silence and hallucinated text on a 3-second synthetic white-noise clip without VAD. Both also misheard the owner's name in the English development recording. Peak sampled child RSS across these no-VAD tests was 249,323,520 bytes for Base and 505,409,536 bytes for Small. Values are sampled process RSS, including shared pages. Small is selected for its lower error on the measured English and Hindi cases. Raw outputs retain timestamp segments, recognized text, elapsed time and real-time factor.

The final Small + Silero configuration emitted no text for the measured silence and noise fixtures. It processed English in 5.398 s (RTF 0.627, WER 10.0%), Hindi in 7.737 s (RTF 0.848, WER 62.5%) and the splice in 9.586 s (RTF 0.533, WER 59.1%). Peak sampled RSS was 517,890,048 bytes. The splice still lost the Hindi portion. The earlier default VAD thresholds clipped parts of the Hindi recording and are retained separately in the benchmark artifacts.

The installed Small model remains unsuitable for unattended extraction of Hindi or multilingual commitments based on this small sample. The speech corpus is for model selection. Downstream evaluation uses a separate synthetic set of written meetings. No human ratings were collected. [Benchmark commands](../../benchmarks/meetings/README.md)

## Part 05B bounded diagnostic

Whisper Small Q5_1 and Silero v6.2.0 were reused. Only VAD speech padding varied in the comparison. The threshold stayed at 0.35 and the minimum silence interval at 240 ms. All recognition stayed in the source language. The English and mixed-language default still uses 180 ms of padding. The measured 350 ms setting applies only when Hindi is explicitly selected. [Whisper CLI v1.8.3](https://github.com/ggml-org/whisper.cpp/blob/v1.8.3/examples/cli/cli.cpp)

| Saved fixture | Language selection | Padding | WER or result | Actual wall time |
| --- | --- | ---: | --- | ---: |
| Hindi | Auto-detect | 180 ms | 62.5% WER | 12.933 s |
| Hindi | Hindi | 180 ms | 62.5% WER | 8.333 s |
| Hindi | Hindi | 350 ms | 58.3% WER | 7.897 s |
| Silence | Hindi | 350 ms | Empty, amplitude bypass | 0.005 s |
| Noise | Hindi | 350 ms | Empty after VAD | 0.648 s |
| English–Hindi splice | Auto-detect | 180 ms | 59.1% WER | 9.463 s |

The Hindi result still misrecognized phrases such as `कुछ अणुओं` and `अस्थिर केंद्रक`. The unchanged splice configuration again lost the Hindi portion and rendered “Maya Patel” as “My upotel.” This artificial splice provides no evidence of dependable natural Hinglish recognition. The apparent padding improvement is specific to one Hindi clip. Reproduce the six diagnostic attempts with `backend/.venv/Scripts/python.exe scripts/benchmarks/part_05_speech.py --part-05b`. The runner preserves the existing result in `test-output/part-05b/speech-diagnostics.json` and refuses to overwrite it.

In Chromium, the saved English clip returned identical text on explicit English upload and Auto-detect retry. Both preserved “by Friday” and rendered “Maya Patel” as “My upotel.” Browser-observed elapsed times were 11.809 s and 14.814 s, respectively. These include application and browser overhead. The raw results are in `test-output/part-05b/browser-speech.json`.
