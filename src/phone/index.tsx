import { useEffect, useRef, useState, type ComponentRef } from 'react'
import {
  Animated,
  BackHandler,
  Keyboard,
  KeyboardAvoidingView,
  Platform,
  StyleSheet,
  View,
} from 'react-native'
import type { AppId, Item, Person, Story } from '../model'
import { useCue } from '../sound'
import { Edge, HomeBar, layerProps, Sheet, useLayer } from './Layers'
import { appIds, ink, Status } from './device'
import { Home, Shortcuts, NotificationCenter, sideBySideHome, type Menu, type Recent } from './Home'
import { nativeDriver, useReducedMotion } from '../motion'
import { Contacts } from './Contacts'
import { Inboxes } from './Inboxes'
import { PhotoViewer } from './PhotoViewer'
import { EvidencePin, RecordView } from './RecordView'

type PhoneProps = {
  story: Story
  active?: boolean
  onTouchStart?: () => void
  solved: number
  pins: string[]
  readIds: string[]
  onRead: (id: string) => void
  onPin: (id: string) => void
  target?: { id: string; nonce: number }
  onMenu: () => void
}

type App = AppId | 'search' | 'contacts'

export function Phone({
  story,
  active = true,
  onTouchStart,
  solved,
  pins,
  readIds,
  onRead,
  onPin,
  target,
  onMenu,
}: PhoneProps) {
  const [app, setApp] = useState<App>()
  const [contact, setContact] = useState<Person>()
  const [record, setRecord] = useState<string>()
  // A board link can reopen a thread already visible in the other pane.
  const [threadOpen, setThreadOpen] = useState(0)
  const [photo, setPhoto] = useState<string>()
  const [query, setQuery] = useState('')
  const [recents, setRecents] = useState<Recent[]>([])
  const [menu, setMenu] = useState<Menu>()
  const reduced = useReducedMotion()
  const flick = useRef(new Animated.Value(0)).current
  const cue = useCue()
  const [bounds, setBounds] = useState({ width: 390, height: 700 })
  const root = useRef<ComponentRef<typeof View>>(null)
  const [top, setTop] = useState(0)
  const [typing, setTyping] = useState(false)
  useEffect(() => {
    if (Platform.OS === 'web') return
    const show = Keyboard.addListener(Platform.OS === 'ios' ? 'keyboardWillShow' : 'keyboardDidShow', () =>
      setTyping(true),
    )
    const hide = Keyboard.addListener(Platform.OS === 'ios' ? 'keyboardWillHide' : 'keyboardDidHide', () =>
      setTyping(false),
    )
    return () => {
      show.remove()
      hide.remove()
    }
  }, [])
  useEffect(() => {
    if (!active) Keyboard.dismiss()
  }, [active])
  const visible = story.items
    .filter((item) => (item.unlock ?? 0) <= solved)
    .sort((a, b) => (b.unlock ?? 0) - (a.unlock ?? 0))
  const unread = visible.filter((item) => !readIds.includes(item.id))
  const current = visible.find((item) => item.id === record)

  function home() {
    setMenu(undefined)
    setApp(undefined)
    setContact(undefined)
    setRecord(undefined)
    setQuery('')
    setPhoto(undefined)
    Keyboard.dismiss()
  }
  function launch(destination: App, item?: Item) {
    if (!app || destination !== app) cue('open')
    else if (item) cue('page')
    if (item) {
      Keyboard.dismiss()
      if (item.app === 'messages') setThreadOpen((n) => n + 1)
      onRead(item.id)
    }
    if (app !== destination) {
      setQuery('')
      setContact(undefined)
    }
    const opened = item?.app ?? destination
    if (opened !== 'search' && opened !== 'contacts') {
      setRecents((prev) => [{ app: opened, id: item?.id }, ...prev.filter((r) => r.app !== opened)])
    }
    setMenu(undefined)
    setApp(destination)
    setRecord(item?.id)
    setPhoto(undefined)
  }

  function switchToPrevious(direction: number) {
    const previous = recents.find((r) => r.app !== (current?.app ?? app))
    if (!previous) return
    if (!reduced) {
      flick.setValue(direction * bounds.width * 0.32)
      Animated.spring(flick, { toValue: 0, speed: 27, bounciness: 1, useNativeDriver: nativeDriver }).start()
    }
    Keyboard.dismiss()
    launch(
      previous.app,
      visible.find((i) => i.id === previous.id),
    )
  }
  function shortcuts(which: Menu) {
    cue('switch')
    setMenu(which)
  }
  // Recovered entries arrive in batches. Surface the next notification
  // instead of leaving the player inside the evidence they just used.
  useEffect(() => {
    home()
  }, [solved])

  // The board may reopen the same piece of evidence twice in a row.
  useEffect(() => {
    const item = visible.find((i) => i.id === target?.id)
    if (item) launch(item.app, item)
  }, [target?.id, target?.nonce])

  useEffect(() => {
    if (!active) return
    const back = () => {
      if (menu) setMenu(undefined)
      else if (photo) setPhoto(undefined)
      else if (record) setRecord(undefined)
      else if (contact) setContact(undefined)
      else if (app) home()
      else onMenu()
      return true
    }
    if (Platform.OS === 'android') {
      const sub = BackHandler.addEventListener('hardwareBackPress', back)
      return () => sub.remove()
    }
    if (Platform.OS === 'web') {
      const key = (e: KeyboardEvent) => {
        // The native Modal handles its own Escape key.
        if (e.key === 'Escape' && !photo) back()
      }
      document.addEventListener('keydown', key)
      return () => document.removeEventListener('keydown', key)
    }
  }, [app, record, photo, active, onMenu, menu, contact])

  const { scene: destination, progress: opening } = useLayer(app, 300)
  const { scene: detail, progress: reading } = useLayer(current, 244)
  // The launcher scales out from its column while the wallpaper recedes.
  const slot =
    destination && destination !== 'search' && destination !== 'contacts' ? appIds.indexOf(destination) : -1
  const landscape = sideBySideHome(bounds.width, bounds.height)
  const dock = slot >= 0 && slot < 3
  const column = destination === 'contacts' ? -1.5 : slot < 0 ? 0 : dock ? slot - 1 : slot - 3.5
  const rowWidth = Math.min(366, landscape ? (bounds.width - 52) / 2 : bounds.width - 28)
  const originX = (landscape ? bounds.width * 0.25 : 0) + (column * rowWidth) / (dock ? 3 : 4)
  const originY = Math.max(0, bounds.height / 2 - (dock ? 62 : destination === 'search' ? 134 : 204))
  const surface = current?.app ?? destination
  const appColor = surface === 'feed' ? '#F8F6F4' : surface === 'photos' ? '#060709' : ink
  const photos = visible.filter((i) => i.app === 'photos' && i.image)
  const index = photos.findIndex((item) => item.id === detail?.id)
  const album =
    index < 0 || !destination
      ? undefined
      : {
          photos,
          index,
          show: (item: Item) => {
            launch(destination, item)
            if (photo) setPhoto(item.image)
          },
        }
  const visibleRecord =
    detail && (detail.app === destination || destination === 'search' || destination === 'contacts')
  return (
    <View
      ref={root}
      style={s.root}
      onTouchStart={onTouchStart}
      onPointerDown={onTouchStart}
      onLayout={({ nativeEvent: { layout } }) => {
        // Ignore a temporarily hidden pane when folding onto the board.
        if (!layout.width || !layout.height) return
        setBounds(layout)
        if (Platform.OS === 'ios') root.current?.measureInWindow((_, y) => setTop(y))
      }}
    >
      <Animated.View
        {...layerProps(!app && !menu)}
        style={[
          StyleSheet.absoluteFill,
          {
            transform: [{ scale: opening.interpolate({ inputRange: [0, 1], outputRange: [1, 0.93] }) }],
            opacity: opening.interpolate({ inputRange: [0, 0.85, 1], outputRange: [1, 0.28, 0] }),
          },
        ]}
      >
        <Home
          key={solved}
          items={visible}
          story={story}
          launch={launch}
          shortcuts={shortcuts}
          hasRecents={recents.length > 0}
          unread={unread}
        />
      </Animated.View>
      {destination && (
        <Animated.View
          {...layerProps(!!app && !photo)}
          style={[
            StyleSheet.absoluteFill,
            {
              backgroundColor: appColor,
              borderRadius: opening.interpolate({ inputRange: [0, 0.72, 1], outputRange: [85, 36, 0] }),
              overflow: 'hidden',
              opacity: opening.interpolate({ inputRange: [0, 0.44, 1], outputRange: [0, 1, 1] }),
              transform: [
                { translateX: flick },
                {
                  translateX: opening.interpolate({
                    inputRange: [0, 1],
                    outputRange: [originX, 0],
                  }),
                },
                {
                  translateY: opening.interpolate({
                    inputRange: [0, 1],
                    outputRange: [originY, 0],
                  }),
                },
                { scale: opening.interpolate({ inputRange: [0, 1], outputRange: [0.34, 1] }) },
              ],
            },
          ]}
        >
          <KeyboardAvoidingView
            style={s.body}
            keyboardVerticalOffset={top}
            behavior={Platform.OS === 'ios' ? 'padding' : undefined}
          >
            {!(typing && bounds.height < 540) && <Status story={story} light={surface === 'feed'} />}
            <View style={s.body}>
              <Animated.View
                {...layerProps(!current)}
                style={[
                  StyleSheet.absoluteFill,
                  {
                    transform: [
                      {
                        translateX: reading.interpolate({
                          inputRange: [0, 1],
                          outputRange: [0, -bounds.width * 0.2],
                        }),
                      },
                    ],
                    opacity: reading.interpolate({ inputRange: [0, 1], outputRange: [1, 0.3] }),
                  },
                ]}
              >
                {destination === 'contacts' ? (
                  <Contacts
                    story={story}
                    items={visible}
                    home={home}
                    readIds={readIds}
                    pins={pins}
                    width={bounds.width}
                    selected={contact}
                    select={setContact}
                    open={(item) => launch('contacts', item)}
                  />
                ) : (
                  <Inboxes
                    key={destination}
                    app={destination}
                    items={visible}
                    story={story}
                    readIds={readIds}
                    pins={pins}
                    onPin={onPin}
                    active={active && !!app && !current}
                    query={query}
                    onQuery={setQuery}
                    open={(item) => launch(destination, item)}
                    home={home}
                  />
                )}
              </Animated.View>
              {active && app && !current && !contact && (
                <Edge progress={opening} width={bounds.width} back={home} />
              )}
              {visibleRecord && (
                <Sheet
                  width={bounds.width || 390}
                  progress={reading}
                  shown={!!current}
                  edgeSwipe={!album}
                  backgroundColor={detail.app === 'feed' ? '#F8F6F4' : appColor}
                  back={() => setRecord(undefined)}
                >
                  <RecordView
                    key={album ? 'photos' : detail.app === 'messages' ? 'thread-' + threadOpen : detail.id}
                    story={story}
                    item={detail}
                    siblings={visible.filter((i) => i.app === detail.app)}
                    open={(item) => launch(destination, item)}
                    returnLabel={
                      destination === 'contacts'
                        ? 'Contacts'
                        : destination === 'search'
                          ? 'Search'
                          : undefined
                    }
                    query={query}
                    pinned={pins.includes(detail.id)}
                    onPin={() => onPin(detail.id)}
                    onHome={home}
                    onBack={() => setRecord(undefined)}
                    inspect={setPhoto}
                    active={active && !photo && !!current}
                    album={album}
                  />
                </Sheet>
              )}
            </View>
            {!typing && (
              <HomeBar
                light={surface === 'feed'}
                progress={opening}
                height={bounds.height}
                home={home}
                previous={recents.some((r) => r.app !== (current?.app ?? app)) ? switchToPrevious : undefined}
              />
            )}
          </KeyboardAvoidingView>
        </Animated.View>
      )}
      {active && menu === 'alerts' && !app && (
        <NotificationCenter story={story} unread={unread} launch={launch} close={() => setMenu(undefined)} />
      )}
      {active && menu && menu !== 'alerts' && !app && (
        <Shortcuts
          which={menu}
          items={visible}
          recents={recents}
          launch={launch}
          close={() => setMenu(undefined)}
        />
      )}
      {active && photo && current && (
        <PhotoViewer
          image={photo}
          title={current.title}
          album={album}
          pin={
            album && (
              <EvidencePin compact pinned={pins.includes(current.id)} onPress={() => onPin(current.id)} />
            )
          }
          close={() => setPhoto(undefined)}
        />
      )}
    </View>
  )
}
const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: ink, overflow: 'hidden' },
  body: { flex: 1 },
})
