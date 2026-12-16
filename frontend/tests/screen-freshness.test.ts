import { describe, expect, it } from 'vitest'
import { frameChanged } from '../src/features/screen/freshness'

describe('local screen frame freshness', () => {
  const source = {width:192,height:108,pixels:new Uint8ClampedArray(192*108*4)}
  it('detects a small high-contrast edit and a source resize', () => {
    const pixels=source.pixels.slice()
    for (let offset=0;offset<16;offset+=4) pixels[offset]=120
    expect(frameChanged(source,{...source,pixels})).toBe(true)
    expect(frameChanged(source,{...source,width:193})).toBe(true)
  })
  it('keeps identical frames and ignores a single changed pixel', () => {
    const pixels=source.pixels.slice()
    expect(frameChanged(source,{...source,pixels})).toBe(false)
    pixels[0]=255
    expect(frameChanged(source,{...source,pixels})).toBe(false)
  })
})
