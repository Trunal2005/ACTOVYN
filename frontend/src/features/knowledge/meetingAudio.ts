const secondsLimit = 1800
const samplesPerSecond = 16000

export async function prepareMeetingAudio(blob: Blob): Promise<Blob> {
  if (blob.size > 100 * 1024 * 1024) throw new Error('Choose a recording under 100 MiB.')
  const context = new AudioContext()
  let decoded: AudioBuffer
  try {
    decoded = await context.decodeAudioData(await blob.arrayBuffer())
  } catch {
    throw new Error('This browser could not decode the recording. Use a PCM WAV file.')
  } finally { await context.close() }
  if (decoded.duration > secondsLimit || decoded.duration <= 0) throw new Error('Choose audio between one sample and 30 minutes.')
  const samples = Math.max(1, Math.ceil(decoded.duration * samplesPerSecond))
  const offline = new OfflineAudioContext(1, samples, samplesPerSecond)
  const source = offline.createBufferSource()
  source.buffer = decoded
  source.connect(offline.destination)
  source.start()
  const pcm = (await offline.startRendering()).getChannelData(0)
  const wav = new DataView(new ArrayBuffer(44 + 2 * samples))
  function fourcc(at: number, text: string) {
    for (let index = 0; index < 4; index++) wav.setUint8(at+index, text.charCodeAt(index))
  }
  fourcc(0, 'RIFF'); wav.setUint32(4, 36 + 2 * samples, true); fourcc(8, 'WAVE')
  fourcc(12, 'fmt '); wav.setUint32(16, 16, true); wav.setUint16(20, 1, true); wav.setUint16(22, 1, true)
  wav.setUint32(24, samplesPerSecond, true); wav.setUint32(28, samplesPerSecond * 2, true)
  wav.setUint16(32, 2, true); wav.setUint16(34, 16, true); fourcc(36, 'data'); wav.setUint32(40, samples * 2, true)
  pcm.forEach((sample, index) => wav.setInt16(44+index*2, Math.max(-1, Math.min(sample, 1)) * (sample < 0 ? 32768 : 32767), true))
  return new Blob([wav.buffer], { type: 'audio/wav' })
}
