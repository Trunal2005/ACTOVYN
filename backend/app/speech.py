"""Offline Whisper adapter for a bounded PCM WAV source."""
from array import array
from dataclasses import dataclass
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from typing import Literal
import wave

import psutil

SPEECH_ROOT = Path(os.environ.get('ACTOVYN_SPEECH_HOME') or
                   Path(__file__).resolve().parents[2] / 'data' / 'tools' / 'speech')
MODEL = 'ggml-small-q5_1.bin'
MODEL_BYTES = 190085487
VAD_MODEL = 'ggml-silero-v6.2.0.bin'
MAX_SECONDS = 1800
RATE = 16000
MAX_BYTES = MAX_SECONDS * RATE * 2 + 4096
Language = Literal['auto', 'en', 'hi']
WHISPER_LANGUAGES = {'auto': 'auto', 'en': 'en', 'hi': 'hi'}
RUNTIME_LABEL = 'whisper.cpp v1.8.3 CPU'
THREADS = 6
NO_SPEECH_THRESHOLD = 0.6
VAD_THRESHOLD = 0.35
VAD_MIN_SILENCE_MS = 240
VAD_PADDING_MS = 180
HINDI_VAD_PADDING_MS = 350


class SpeechError(Exception):
    pass


def runtime():
    executable = next(iter(sorted((SPEECH_ROOT / 'whisper-v1.8.3').rglob('whisper-cli.exe'))), None)
    model = SPEECH_ROOT / MODEL
    if executable and model.is_file() and model.stat().st_size == MODEL_BYTES:
        return executable, model
    return None


def vad_path():
    model = SPEECH_ROOT / VAD_MODEL
    return model if model.is_file() and model.stat().st_size == 885098 else None


@dataclass(frozen=True)
class SpeechConfiguration:
    language: Language
    vad: Path | None
    vad_padding_ms: int = VAD_PADDING_MS

    def metadata(self, reported_language: str | None) -> dict:
        return {'language': self.language, 'reported_language': reported_language, 'runtime': RUNTIME_LABEL,
                'model': MODEL, 'threads': THREADS, 'translate': False, 'no_speech_threshold': NO_SPEECH_THRESHOLD,
                'vad': {'model': self.vad.name, 'threshold': VAD_THRESHOLD, 'min_silence_ms': VAD_MIN_SILENCE_MS,
                        'padding_ms': self.vad_padding_ms} if self.vad else None}


def speech_configuration(language: Language, *, use_vad=True, vad_padding_ms=None):
    if language not in WHISPER_LANGUAGES:
        raise SpeechError('Select Auto-detect, English, or Hindi.')
    if vad_padding_ms is None:
        vad_padding_ms = HINDI_VAD_PADDING_MS if language == 'hi' else VAD_PADDING_MS
    return SpeechConfiguration(language, vad_path() if use_vad else None, vad_padding_ms)


def inspect_audio(raw):
    try:
        with wave.open(BytesIO(raw), 'rb') as stream:
            if (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()) != (1, 2, RATE):
                raise SpeechError('Use mono 16 kHz PCM WAV or normalize the recording in MeetingFlow.')
            frames = stream.getnframes()
            if not 0 < frames <= RATE * MAX_SECONDS:
                raise SpeechError('Audio must contain samples and be at most 30 minutes.')
            pcm = stream.readframes(frames)
            if len(pcm) != frames * 2:
                raise SpeechError('The WAV file is incomplete.')
    except (wave.Error, EOFError, ValueError) as exc:
        raise SpeechError('The upload does not contain a valid PCM WAV recording.') from exc
    samples = array('h', pcm)
    return round(frames * 1000 / RATE), max(abs(sample) for sample in samples) < 120


def transcribe(raw, language, cancelled, *, benchmark_model=None, use_vad=True, configuration=None):
    config = configuration if configuration is not None else speech_configuration(language, use_vad=use_vad)
    if language != config.language or language not in WHISPER_LANGUAGES:
        raise SpeechError('Select Auto-detect, English, or Hindi.')
    duration, silent = inspect_audio(raw)
    if silent:
        return [], None, duration, 'No speech detected above the input level threshold.'
    ready = runtime()
    if not ready:
        raise SpeechError('Local Whisper is unavailable. Transcript import remains available.')
    executable, model = ready
    if benchmark_model is not None:
        model = benchmark_model
    with TemporaryDirectory(prefix='actovyn-whisper-') as temporary:
        folder = Path(temporary)
        record = folder / 'input.wav'
        target = folder / 'result'
        record.write_bytes(raw)
        args = [str(executable), '-m', str(model), '-f', str(record), '-l', WHISPER_LANGUAGES[language], '-t', str(THREADS),
                '-ng', '-oj', '-of', str(target), '-nt', '-np', '-sns', '-nth', str(NO_SPEECH_THRESHOLD)]
        if config.vad:
            args.extend(['--vad', '-vm', str(config.vad), '-vsd', str(VAD_MIN_SILENCE_MS),
                         '-vt', str(VAD_THRESHOLD), '-vp', str(config.vad_padding_ms)])
        deadline = monotonic() + min(1200, max(120, duration / 1000 * 3))
        with subprocess.Popen(args, cwd=executable.parent, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as process:
            try:
                while process.poll() is None:
                    if cancelled.wait(.15) or monotonic() > deadline:
                        raise SpeechError('Transcription cancelled or reached its time limit.')
                    try:
                        if psutil.Process(process.pid).memory_info().rss > 1450 * 1024 * 1024:
                            raise SpeechError('Transcription reached its memory limit.')
                    except psutil.NoSuchProcess:
                        break
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=10)
        result = target.with_suffix('.json')
        if process.returncode or not result.is_file() or result.stat().st_size > 8_000_000:
            raise SpeechError('Whisper could not complete this recording.')
        data = json.loads(result.read_text(encoding='utf-8'))
    segments = []
    for item in data.get('transcription', []):
        offsets = item['offsets']
        text = item['text'].strip()
        first, last = min(duration, max(0, offsets['from'])), min(duration, offsets['to'])
        if text and last > first and not (text.startswith('[') and text.endswith(']')):
            segments.append({'text':text,'start_ms':first,'end_ms':last,'speaker':None})
    return segments, data.get('result', {}).get('language'), duration, None if segments else 'Whisper returned no speech segments.'
