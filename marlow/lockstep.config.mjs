// The Swift game (game3d/) is the original. This C++ one is written after it by hand, file by file. Here is which part comes
// from where, so that a change over there says by itself what has to be carried over, and how every platform is built.
//
//   node tools/lockstep/lockstep.mjs                                what is up to date
//   node tools/lockstep/lockstep.mjs status --source origin/main    the same against what main has now
//   node tools/lockstep/lockstep.mjs diff seats --source origin/main
//   node tools/lockstep/lockstep.mjs agree seats                    after porting it
//
// tools/lockstep/README.md explains the rest. Paths are from the top of the repository, commands run in marlow/.

const swift = (folder, ...names) => `game3d/${folder}/{${names.join(',')}}`
const cpp = (...names) => `marlow/src/{${names.join(',')}}`
const glsl = (...names) => `marlow/shaders/{${names.join(',')}}`
const port = (files, more) => ({ cpp: { title: 'C++', files, ...more } })

const artwork = {
  file: '../game3d/packs/city/tiles',
  help: 'needs all of game3d/ in this checkout, not a sparse one',
}
const cooked = { file: 'build/content/street.bin', help: 'cook it first: make content' }
const emscripten = process.env.EMSDK
  ? 'emcc'
  : { file: 'build/emsdk/emsdk_env.sh', help: 'needs Emscripten in build/emsdk: platforms/PORTS.md' }

// what each platform is built from, beside the cooked content
const code = ['marlow/src/**', 'marlow/shaders/**', 'marlow/third_party/**']
const cmake = [...code, 'marlow/CMakeLists.txt']
const apple = [
  ...code,
  'marlow/project.yml',
  'marlow/tools/{apple.sh,stage_mobile.py,stage_phone.py,squeeze_phone.py,squeeze_web.py}',
  'benchmark/App/Media.xcassets/**',
]

export default {
  name: 'Marlow',
  root: '..',
  out: 'build/lockstep',

  // Every file of the native game that is in scope has to belong to a part below. Tours, test desks and the
  // eight-chapter case (all of Game/ but two files) are not in scope: platforms/FROZEN.md.
  whole: [
    'game3d/{App,Engine,Slice,city}/*.swift',
    'game3d/Engine/*.metal',
    'game3d/Engine/*.h',
    '!game3d/App/*Tour.swift',
    '!game3d/App/{PlayDesk.swift,Touches.swift}',
    '!game3d/Slice/PhoneTest.swift',
  ],

  twins: {
    renderer: {
      title: 'Renderer, frame and film',
      source: swift('Engine', 'Renderer.swift', 'Common.h'),
      copies: port([cpp('renderer.cpp', 'renderer.hpp', 'enlarge.hpp', 'enlarge.mm')]),
    },
    budget: {
      title: 'Speed, heat and memory',
      source: [swift('App', 'Governor.swift'), swift('Engine', 'Means.swift')],
      copies: port([cpp('governor.hpp', 'means.hpp')]),
    },
    street: {
      title: 'Street and city, as they look',
      source: swift(
        'Engine',
        'City.swift',
        'City.metal',
        'Street.swift',
        'Street.metal',
        'Sight.swift',
        'Thin.swift',
      ),
      copies: port([
        cpp(
          'blocks.cpp',
          'blocks.hpp',
          'vehicles.cpp',
          'vehicles.hpp',
          'rays.cpp',
          'rays.hpp',
          'plan.hpp',
          'plan.inl',
        ),
        glsl('street.glsl', 'vehicles.glsl', 'headlamps.glsl', 'local_rays.glsl'),
      ]),
    },
    rooms: {
      title: 'Rooms',
      source: [
        swift('Engine', 'Room.swift', 'Room.metal', 'Room.h'),
        swift('Game', 'World.swift'),
        swift('App', 'Doorway.swift', 'Screens.swift'),
        swift('city', 'Entrance.swift'),
      ],
      copies: port([cpp('rooms.cpp', 'rooms.hpp', 'walk.cpp', 'walk.hpp'), glsl('rooms.glsl')], {
        how: 'Pictures: tests/parity/rooms.py. The way round an open door: tools/parity-round.sh.',
      }),
    },
    cabin: {
      title: 'Inside the car',
      source: swift('Engine', 'Cabin.swift', 'Cabin.metal', 'Cabin.h'),
      copies: port([cpp('vehicles.cpp', 'vehicles.hpp'), glsl('cabin_windows.glsl', 'vehicles.glsl')]),
    },
    rain: {
      title: 'Rain and water',
      source: swift('Engine', 'Rain.swift', 'Rain.metal'),
      copies: port([
        cpp('atmosphere.cpp', 'atmosphere.hpp', 'pond.cpp', 'pond.hpp'),
        glsl('pond.glsl', 'pond_common.glsl', 'street.glsl'),
      ]),
    },
    glass: {
      title: 'Water on the windows',
      source: swift('Engine', 'Glass.swift', 'Glass.metal'),
      copies: port([cpp('glass.cpp', 'glass.hpp', 'glass_water.hpp'), glsl('glass.glsl')]),
    },
    people: {
      title: 'People',
      source: [
        swift('Engine', 'Face.swift', 'Face.metal', 'Jules.swift', 'Jules.metal'),
        swift('Slice', 'Lips.swift'),
      ],
      copies: port(
        [
          cpp(
            'characters.cpp',
            'characters.hpp',
            'body.hpp',
            'crowd.inl',
            'garment.inl',
            'air.inl',
            'grief.inl',
          ),
          glsl('characters.glsl'),
        ],
        { how: 'Pictures: tools/test_bodies.sh, then tests/parity/people.sh and people.py.' },
      ),
    },
    hands: {
      title: 'Hands',
      source: [swift('Engine', 'Hands.swift', 'Hands.metal'), swift('Game', 'DoorHand.swift')],
      copies: port([cpp('hands.inl', 'door_hand.inl'), glsl('characters.glsl')]),
    },
    phones: {
      title: 'The two phones',
      source: [
        swift('Engine', 'HeldScreen.swift', 'HeldScreen.metal'),
        swift('Slice', 'Handset.swift', 'HandsetPages.swift', 'PhoneShell.swift', 'LiveGlass.swift'),
      ],
      copies: port(
        [cpp('phone.inl', 'phone_pages.inl', 'shell.hpp', 'handset.hpp'), glsl('characters.glsl')],
        {
          how: 'Glass and pages against the numbers of the Swift game: tools/test_handset.sh.',
        },
      ),
    },
    story: {
      title: 'Voicemail',
      source: swift(
        'Slice',
        'Slice.swift',
        'SliceViews.swift',
        'Talk.swift',
        'Things.swift',
        'Closing.swift',
        'Laptop.swift',
      ),
      copies: port([
        cpp(
          'story.cpp',
          'story.hpp',
          'episode.cpp',
          'episode.hpp',
          'story_ui.cpp',
          'story_ui.hpp',
          'closing.inl',
          'laptop.inl',
          'room_touch.inl',
        ),
      ]),
    },
    seats: {
      title: 'Getting in and out, Sam on foot',
      source: swift('city', 'Boarding.swift', 'Seating.swift', 'Companion.swift'),
      copies: port(
        [cpp('boarding.cpp', 'boarding.hpp', 'seating.cpp', 'seating.hpp', 'companion.cpp', 'companion.hpp')],
        { proof: 'tools/parity-boarding.sh' },
      ),
    },
    car: {
      title: 'Driving',
      source: swift('city', 'Car.swift', 'Rig.swift', 'Ground.swift', 'CityGround.swift'),
      copies: port([cpp('motor.hpp', 'motor.inl', 'drive.cpp', 'drive.hpp', 'space.hpp')], {
        proof: 'tools/parity-city.sh',
      }),
    },
    crash: {
      title: 'Crashes',
      source: swift(
        'city',
        'Crush.swift',
        'Smash.swift',
        'Wreck.swift',
        'Pileup.swift',
        'Posts.swift',
        'Shards.swift',
        'Loose.swift',
      ),
      copies: port(
        [
          cpp(
            'crash.cpp',
            'crash.hpp',
            'crush.hpp',
            'crush.inl',
            'smash.hpp',
            'smash.inl',
            'wreck.hpp',
            'wreck.inl',
          ),
          cpp(
            'pileup.hpp',
            'pileup.inl',
            'posts.hpp',
            'posts.inl',
            'shards.hpp',
            'shards.inl',
            'loose.hpp',
            'loose.inl',
          ),
        ],
        { proof: 'tools/parity-crash.sh' },
      ),
    },
    damage: {
      title: 'What a crash leaves, as it looks',
      source: swift('Engine', 'Bent.swift', 'Bent.metal', 'Bent.h', 'Felled.swift', 'Dark.swift', 'Dark.h'),
      copies: port([
        cpp('bent.cpp', 'bent.hpp', 'felled.cpp', 'felled.hpp', 'dark.cpp', 'dark.hpp'),
        glsl('bent.glsl', 'bent_noise.glsl', 'bent_skin.glsl'),
      ]),
    },
    traffic: {
      title: 'Traffic',
      source: swift('city', 'Traffic.swift', 'Route.swift'),
      copies: port([cpp('traffic.hpp', 'traffic.inl', 'network.hpp', 'network.inl')], {
        proof: 'tools/parity-town.sh 5',
      }),
    },
    roam: {
      title: 'The open city',
      source: [swift('city', 'Roam.swift'), swift('App', 'CityPlay.swift')],
      copies: port([cpp('ours.hpp', 'ours.inl', 'roads.cpp', 'roads.hpp')]),
    },
    map: {
      title: 'Map and controls',
      source: swift('city', 'MapViews.swift', 'CityHud.swift'),
      copies: port([
        cpp('places.hpp', 'places.inl', 'city_map.inl', 'hud.cpp', 'hud.hpp', 'drive_pad.hpp'),
        glsl('hud.glsl'),
        'marlow/src/ios/*.swift',
      ]),
    },
    sound: {
      title: 'Sound',
      source: [
        swift('Engine', 'Sound.swift'),
        swift('city', 'CarVoice.swift', 'Radio.swift', 'Din.swift'),
        swift('App', 'RadioButton.swift'),
      ],
      copies: port(
        [
          cpp('ambience.cpp', 'ambience.hpp', 'stage_sound.hpp', 'stage_sound.inl', 'din.cpp', 'din.hpp'),
          cpp('narration.cpp', 'narration.hpp'),
        ],
        { proof: 'tools/test_sound.sh --native' },
      ),
    },
    app: {
      title: 'Title, menus and the frame',
      source: swift('App', 'GameApp.swift', 'Stage.swift'),
      copies: port([cpp('main.cpp', 'menu.inl', 'settings.hpp', 'settings.inl')]),
    },
  },

  versions: {
    content: {
      title: 'Cooked content',
      // what the cook opens, Swift files included: it takes the words of the story and many numbers out of them
      from: [
        'game3d/{packs,audio,Slice}/**',
        'game3d/listen/sound/**',
        'game3d/city/*.swift',
        'game3d/Engine/{Rain.swift,sounds.json}',
        'game3d/art/city_map*.png',
        'benchmark/Assets/**',
        'marlow/{credits,data,shaders}/**',
        'marlow/tools/cook_*',
        'marlow/tools/{inputs.sh,prepare.sh,episode.sh,shaders.sh,originals.py,room_chunks.py,things.py}',
      ],
      needs: [
        {
          on: 'darwin',
          help: 'cooked on a Mac: copy build/content, build/original and build/generated from there',
        },
        artwork,
      ],
      make: ['tools/inputs.sh', 'tools/prepare.sh'],
      gives: 'build/content',
    },
    mac: {
      title: 'Mac',
      after: 'content',
      from: apple,
      needs: [cooked, 'xcodegen', 'xcodebuild'],
      make: 'tools/apple.sh mac',
      try: 'tools/test.sh',
      gives: 'build/free-mac/Build/Products/Release/Marlow.app',
    },
    iphone: {
      title: 'iPhone',
      after: ['content', 'mac'], // after the Mac only because both write Marlow.xcodeproj
      from: [...apple, 'game3d/Phone/PhoneAssets/InstrumentSerif-Regular.ttf'],
      needs: [cooked, 'xcodegen', 'xcodebuild'],
      make: 'tools/apple.sh ios',
      gives: 'build/free-phone/Build/Products/Release-iphoneos/Marlow.app',
    },
    web: {
      title: 'Browser',
      after: 'content',
      from: [
        ...cmake,
        'marlow/platforms/web/**',
        'marlow/tools/{web.sh,web_poster.sh,stage_mobile.py,pack_web.py,squeeze_web.py}',
        'game3d/Phone/PhoneAssets/InstrumentSerif-*',
        'films/look/renders/marlow_front_4k_v2.png',
      ],
      needs: [cooked, emscripten, 'ninja', 'cmake'],
      make: 'tools/web.sh',
      try: ['node tests/web-assets.mjs', 'node tests/webgl.mjs'],
      gives: 'build/web/marlow.wasm',
    },
    windows: {
      title: 'Windows',
      after: 'content',
      from: [...cmake, 'marlow/tools/win-cross.sh'],
      needs: [
        { on: ['darwin', 'linux'], help: 'on Windows build it with CMake: platforms/PORTS.md' },
        cooked,
        { command: process.env.ZIG ?? 'build/zig-tools/ziglang/zig', help: 'needs Zig: set ZIG' },
      ],
      make: ['tools/shaders.sh', 'tools/win-cross.sh'],
      gives: 'build/windows/marlow.exe',
    },
    android: {
      title: 'Android',
      after: 'content',
      from: [
        ...cmake,
        'marlow/platforms/droid/**',
        'marlow/tools/{android-test.sh,stage_mobile.py,stage_phone.py,squeeze_phone.py,squeeze_web.py}',
      ],
      needs: [
        { on: 'darwin', help: 'tools/android-test.sh is for a Mac: see platforms/PORTS.md' },
        cooked,
        {
          file: process.env.ANDROID_NDK_HOME ?? 'build/ndk/android-ndk-r30',
          help: 'needs the NDK: set ANDROID_NDK_HOME',
        },
        'ninja',
        'cmake',
      ],
      make: 'tools/android-test.sh',
      gives: 'build/droid/marlow-arm64-debug.apk',
    },
  },
}
