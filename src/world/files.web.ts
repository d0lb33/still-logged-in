import { Asset } from 'expo-asset'
import * as THREE from 'three/webgpu'

const get = async (source: number | string) => {
  const answer = await fetch(Asset.fromModule(source as number).uri)
  if (!answer.ok) throw Error('Missing world file')
  return answer
}
export const bytes = async (source: number | string) => new Uint8Array(await (await get(source)).arrayBuffer())
export async function picture(source: number | string) {
  // WebGL ignores the texture flag for decoded bitmaps, so turn the picture here.
  const bitmap = await createImageBitmap(await (await get(source)).blob(), { imageOrientation: 'flipY' })
  const texture = new THREE.Texture(bitmap as unknown as HTMLImageElement)
  texture.flipY = false
  return texture
}
