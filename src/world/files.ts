import { Asset } from 'expo-asset'
import { File } from 'expo-file-system'
import * as THREE from 'three/webgpu'

export async function bytes(source: number | string) {
  const asset = await Asset.fromModule(source as number).downloadAsync()
  return new File(asset.localUri ?? asset.uri).bytes()
}
export async function picture(source: number | string) {
  const packed = await bytes(source)
  const bitmap = await createImageBitmap(packed.slice().buffer as unknown as ImageBitmapSource)
  const texture = new THREE.Texture(bitmap as unknown as HTMLImageElement)
  texture.flipY = true
  return texture
}
