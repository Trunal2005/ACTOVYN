import { describe, expect, it } from 'vitest'
import { waveformPeaks } from './AudioWaveform'

describe('recording waveform', () => {
  it('measures absolute peaks without inventing signal', () => {
    expect(waveformPeaks(new Float32Array([0, -.5, .25, 1]), 2)).toEqual([.5, 1])
    expect(waveformPeaks(new Float32Array(12), 3)).toEqual([0, 0, 0])
    expect(waveformPeaks(new Float32Array(), 4)).toEqual([])
  })
})
