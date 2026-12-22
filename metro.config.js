const { getDefaultConfig } = require('expo/metro-config')
const path = require('path')

const config = getDefaultConfig(__dirname)
config.resolver.assetExts.push('world')

// One copy of three.js, the WebGPU build, whichever way it is imported.
const three = {
  three: 'three/build/three.webgpu.js',
  'three/webgpu': 'three/build/three.webgpu.js',
  'three/tsl': 'three/build/three.tsl.js',
}
config.resolver.resolveRequest = (context, name, platform) => {
  if (three[name]) return { type: 'sourceFile', filePath: path.join(__dirname, 'node_modules', three[name]) }
  if (name.startsWith('three/addons/'))
    return {
      type: 'sourceFile',
      filePath: path.join(__dirname, 'node_modules/three/examples/jsm', name.slice('three/addons/'.length)),
    }
  return context.resolveRequest(context, name, platform)
}
module.exports = config
