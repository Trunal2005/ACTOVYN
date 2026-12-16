export type Sample = { width:number; height:number; pixels:Uint8ClampedArray }

export function frameChanged(previous:Sample,current:Sample) {
  if (previous.width!==current.width || previous.height!==current.height) return true
  let changed = 0
  let strong = 0
  for (let offset=0;offset<previous.pixels.length;offset+=4) {
    const difference = Math.abs(previous.pixels[offset]-current.pixels[offset])
      + Math.abs(previous.pixels[offset+1]-current.pixels[offset+1])
      + Math.abs(previous.pixels[offset+2]-current.pixels[offset+2])
    if (difference>80 && ++strong>=4) return true
    if (difference>48 && ++changed>=12) return true
  }
  return false
}
