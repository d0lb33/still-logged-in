import Ionicons from '@expo/vector-icons/Ionicons'
import { LinearGradient } from 'expo-linear-gradient'
import { type ComponentRef, useMemo, useRef, useState } from 'react'
import {
  Animated,
  Image,
  PanResponder,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native'
import { useHoldReleaseGuard } from './useHoldReleaseGuard'
import { art } from '../art'
import { listingFor } from '../story/catalog'
import { ContactsMark } from './Contacts'
import type { AppId, Item, Story } from '../model'
import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { AppMark, appIds, apps, Avatar, byline, ink, person, preview, Status } from './device'

export type Menu = AppId | 'recent' | 'alerts'
type Props = {
  story: Story
  items: Item[]
  unread: Item[]
  hasRecents: boolean
  shortcuts: (app: Menu) => void
  launch: (app: AppId | 'search' | 'contacts', item?: Item) => void
}

export const sideBySideHome = (width: number, height: number) => height < 465 && width >= 444

export type Recent = { app: AppId; id?: string }

export function Shortcuts({
  which,
  items,
  recents,
  launch,
  close,
}: Pick<Props, 'items' | 'launch'> & {
  which: AppId | 'recent'
  recents: Recent[]
  close: () => void
}) {
  const recent = which === 'recent'
  useHoldReleaseGuard(!recent)
  const rows = recent
    ? recents.map(({ app, id }) => ({ app, item: items.find((i) => i.id === id) }))
    : items
        .filter((i) => i.app === which)
        .slice(0, 3)
        .map((item) => ({ app: item.app, item }))
  return (
    <View accessibilityViewIsModal style={s.overlay}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Close shortcuts"
        style={StyleSheet.absoluteFill}
        onPress={close}
      />
      <Enter style={s.menu} scale={0.92} y={9} duration={205}>
        <View style={s.menuHeading}>
          <Text style={s.heading}>{recent ? 'Recent apps' : apps[which].name}</Text>
          <Pressable accessibilityRole="button" accessibilityLabel="Done" hitSlop={10} onPress={close}>
            <Ionicons name="close-circle" color="#c4c2cc" size={27} />
          </Pressable>
        </View>
        <ScrollView bounces={false}>
          {rows.map(({ app, item }) => (
            <Pressable
              key={item?.id ?? app}
              accessibilityRole="button"
              accessibilityLabel={recent ? 'Resume ' + apps[app].name : 'Open ' + item?.title}
              style={({ pressed }) => [s.quick, pressed && s.pressed]}
              onPress={() => launch(app, item)}
            >
              <AppMark app={app} size={38} />
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={s.alertTitle} numberOfLines={1}>
                  {item?.title ?? apps[app].name}
                </Text>
                <Text style={s.menuDetail} numberOfLines={1}>
                  {recent ? apps[app].name : item?.time}
                </Text>
              </View>
              <Ionicons name="chevron-forward" size={17} color="#bab7c0" />
            </Pressable>
          ))}
        </ScrollView>
        {!recent && (
          <Pressable
            accessibilityRole="button"
            onPress={() => launch(which)}
            style={({ pressed }) => [s.quick, pressed && s.pressed]}
          >
            <Text style={s.alertTitle}>Open {apps[which].name}</Text>
            <Ionicons name="arrow-forward-circle-outline" size={23} color="white" />
          </Pressable>
        )}
      </Enter>
    </View>
  )
}

function Launcher({
  app,
  count,
  size,
  launch,
  shortcuts,
}: {
  shortcuts: Props['shortcuts']
  app: AppId | 'contacts'
  count: number
  size: number
  launch: Props['launch']
}) {
  const dock = app !== 'contacts' && appIds.indexOf(app) < 3
  const name = app === 'contacts' ? 'Contacts' : apps[app].name
  const scale = useRef(new Animated.Value(1)).current
  const reduced = useReducedMotion()
  const press = (pressed: boolean) => {
    if (reduced) return
    Animated.spring(scale, {
      toValue: pressed ? 0.9 : 1,
      speed: 44,
      bounciness: pressed ? 0 : 10,
      useNativeDriver: nativeDriver,
    }).start()
  }
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={name}
      accessibilityHint={count ? count + ' unread' : undefined}
      onLongPress={app === 'contacts' ? undefined : () => shortcuts(app)}
      delayLongPress={400}
      onPressIn={() => press(true)}
      onPressOut={() => press(false)}
      onPress={() => launch(app)}
      style={({ pressed }) => [s.icon, !dock && { width: '25%' }, pressed && s.pressed]}
    >
      <Animated.View style={{ transform: [{ scale }] }}>
        {app === 'contacts' ? <ContactsMark size={size} /> : <AppMark app={app} size={size} />}
        {!!count && (
          <View style={s.badge}>
            <Text style={s.count}>{count}</Text>
          </View>
        )}
      </Animated.View>
      {!dock && (
        <Text numberOfLines={1} style={[s.caption, size < 45 && { fontSize: 10 }]}>
          {name}
        </Text>
      )}
    </Pressable>
  )
}

function Notifications({ unread, story, launch }: Pick<Props, 'unread' | 'story' | 'launch'>) {
  const [id, select] = useState<string>()
  const alert = unread.find((i) => i.id === id) ?? unread[0]
  const more = unread.length > 1
  const x = useRef(new Animated.Value(0)).current
  const reduced = useReducedMotion()
  const move = useRef((d: number) => {})
  move.current = (d) => {
    const next = unread[(unread.indexOf(alert) + d + unread.length) % unread.length]
    select(next?.id)
    x.setValue(0)
  }
  const swipe = useMemo(() => {
    const reset = () =>
      Animated.spring(x, { toValue: 0, useNativeDriver: nativeDriver, speed: 32, bounciness: 3 }).start()
    return PanResponder.create({
      onMoveShouldSetPanResponderCapture: (_, { dx, dy }) =>
        more && Math.abs(dx) > 10 && Math.abs(dx) > Math.abs(dy),
      onPanResponderMove: (_, { dx }) => {
        if (!reduced) x.setValue(dx)
      },
      onPanResponderRelease: (_, { dx, vx }) => {
        if (Math.abs(dx) > 58 || (Math.abs(dx) > 20 && Math.abs(vx) > 0.52)) {
          const dir = Math.sign(dx)
          if (reduced) move.current(-dir)
          else
            Animated.timing(x, { toValue: dir * 370, duration: 115, useNativeDriver: nativeDriver }).start(
              ({ finished }) => {
                if (finished) move.current(-dir)
              },
            )
        } else reset()
      },
      onPanResponderTerminate: reset,
    })
  }, [x, more, reduced])
  if (!alert) return null
  const contact = alert.app === 'messages' && person(story, alert.from)
  return (
    <View style={{ width: '100%' }} {...swipe.panHandlers}>
      {more && <View style={s.stack} />}
      <Animated.View
        style={{
          transform: [{ translateX: x }],
          opacity: x.interpolate({
            inputRange: [-270, 0, 270],
            outputRange: [0, 1, 0],
            extrapolate: 'clamp',
          }),
        }}
      >
        <Enter key={alert.id} duration={260} scale={0.965} y={6}>
          <Pressable
            accessibilityRole="button"
            accessibilityHint={more ? 'Swipe for more notifications' : ''}
            onPress={() => launch(alert.app, alert)}
            style={({ pressed }) => [s.alert, pressed && s.pressed]}
          >
            <LinearGradient
              start={{ x: 0, y: 0 }}
              end={{ x: 0.94, y: 1 }}
              colors={['#403c40f7', '#26272bef', '#161a22f5']}
              style={StyleSheet.absoluteFill}
            />
            {contact ? (
              <View>
                <Avatar story={story} from={alert.from} fallback={alert.title} size={42} />
                <View style={s.overlayIcon}>
                  <AppMark app={alert.app} size={18} />
                </View>
              </View>
            ) : (
              <AppMark app={alert.app} size={38} />
            )}
            <View style={s.alertContent}>
              <View style={s.alertTitleRow}>
                <Text style={s.alertTitle} numberOfLines={1}>
                  {alert.app === 'messages' ? alert.title : byline(story, alert.from) || apps[alert.app].name}
                </Text>
                <Text numberOfLines={1} style={s.alertTime}>
                  {alert.time}
                </Text>
              </View>
              <Text numberOfLines={2} style={s.alertBody}>
                {alert.app === 'messages' ? preview(alert) : alert.title}
              </Text>
            </View>
          </Pressable>
        </Enter>
      </Animated.View>
    </View>
  )
}

export function NotificationCenter({
  story,
  unread,
  launch,
  close,
}: Pick<Props, 'story' | 'unread' | 'launch'> & { close: () => void }) {
  return (
    <View style={[s.overlay, { backgroundColor: '#070810D9' }]} accessibilityViewIsModal>
      <Pressable style={StyleSheet.absoluteFill} onPress={close} accessible={false} />
      <Enter style={s.center} y={-38} duration={255}>
        <View style={s.menuHeading}>
          <Text style={[s.heading, { fontSize: 21 }]}>Notification Center</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Close notifications"
            onPress={close}
            hitSlop={12}
          >
            <Ionicons name="close-circle" size={28} color="#d2d3d7" />
          </Pressable>
        </View>
        <ScrollView contentContainerStyle={{ paddingHorizontal: 12, paddingBottom: 20, gap: 9 }}>
          {!unread.length && (
            <Text style={[s.menuDetail, { textAlign: 'center', paddingVertical: 34 }]}>
              No new notifications
            </Text>
          )}
          {[...new Set(unread.map((i) => i.app))].map((app) => (
            <View key={app} style={s.alertGroup}>
              {unread
                .filter((i) => i.app === app)
                .map((item) => (
                  <Pressable
                    key={item.id}
                    accessibilityRole="button"
                    accessibilityLabel={'Notification · ' + item.title}
                    onPress={() => launch(app, item)}
                    style={({ pressed }) => [s.quick, { paddingHorizontal: 13 }, pressed && s.pressed]}
                  >
                    <AppMark app={app} size={34} />
                    <View style={{ flex: 1, gap: 3 }}>
                      <View style={s.alertTitleRow}>
                        <Text style={s.alertTitle} numberOfLines={1}>
                          {item.title}
                        </Text>
                        <Text numberOfLines={1} style={[s.alertTime, { flexShrink: 0 }]}>
                          {item.time}
                        </Text>
                      </View>
                      <Text style={s.alertBody} numberOfLines={2}>
                        {item.app === 'messages' ? preview(item) : byline(story, item.from) || apps[app].name}
                      </Text>
                    </View>
                  </Pressable>
                ))}
            </View>
          ))}
        </ScrollView>
      </Enter>
    </View>
  )
}

export function Home({ story, items, unread, launch, shortcuts, hasRecents }: Props) {
  const [{ height, width }, dimensions] = useState({ height: 700, width: 390 })
  const landscape = sideBySideHome(width, height)
  const compact = height < 580
  const tiny = height < 458
  const rowWidth = landscape ? (width - 52) / 2 : width - 28
  const size = Math.min(Math.floor(rowWidth / 4) - 10, tiny ? 44 : compact ? 49 : height > 750 ? 63 : 56)
  const installed = appIds.filter((app) => items.some((i) => i.app === app))
  const latest = useRef({ launch, shortcuts })
  latest.current = { launch, shortcuts }
  const root = useRef<ComponentRef<typeof View>>(null)
  const topPull = useRef(false)
  const reduced = useReducedMotion()
  const pull = useRef(new Animated.Value(0)).current
  const gesture = useMemo(() => {
    const settle = () =>
      Animated.spring(pull, { toValue: 0, bounciness: 2, speed: 30, useNativeDriver: nativeDriver }).start()
    return PanResponder.create({
      onStartShouldSetPanResponderCapture: (e) => {
        // The phone may start below system insets or a second pane's toolbar.
        // Use the initial point, before the parent captures a moving finger.
        const y = e.nativeEvent.pageY
        topPull.current = false
        root.current?.measureInWindow((_, top) => {
          topPull.current = y >= top && y < top + 40
        })
        return false
      },
      onMoveShouldSetPanResponderCapture: (_, { dy, dx, numberActiveTouches }) =>
        numberActiveTouches === 1 && dy > 12 && dy > Math.abs(dx) * 1.35,
      onPanResponderMove: (_, { dy }) => {
        if (!reduced) pull.setValue(Math.min(1, Math.max(0, dy / 90)))
      },
      onPanResponderRelease: (_, { dy, vy }) => {
        settle()
        if (dy > 64 || (dy > 28 && vy > 0.65)) {
          if (topPull.current) latest.current.shortcuts('alerts')
          else latest.current.launch('search')
        }
      },
      onPanResponderTerminate: settle,
    })
  }, [pull, reduced])
  const icons = (dock: boolean) =>
    installed
      .filter((app) => appIds.indexOf(app) < 3 === dock)
      .map((app) => (
        <Launcher
          key={app}
          app={app}
          count={unread.filter((i) => i.app === app).length}
          size={size}
          launch={launch}
          shortcuts={shortcuts}
        />
      ))
  return (
    <View
      ref={root}
      style={s.root}
      onLayout={(e) => dimensions(e.nativeEvent.layout)}
      {...gesture.panHandlers}
    >
      <Image source={art[listingFor(story).wallpaper]} style={s.wallpaper} resizeMode="cover" />
      <LinearGradient
        colors={['rgba(3,6,13,.47)', 'rgba(5,9,16,.02)', 'rgba(2,3,9,.76)']}
        locations={[0, 0.4, 1]}
        style={StyleSheet.absoluteFill}
      />
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Notification Center"
        hitSlop={{ bottom: 5 }}
        style={{ width: '100%' }}
        onPress={() => shortcuts('alerts')}
      >
        <Status story={story} home alerts={unread.length} />
      </Pressable>
      <Animated.View
        style={[
          s.home,
          height < 370 && { justifyContent: 'center' },
          landscape && s.horizontal,
          {
            paddingBottom: compact ? 7 : 14,
            transform: [{ translateY: pull.interpolate({ inputRange: [0, 1], outputRange: [0, 13] }) }],
          },
        ]}
      >
        {(landscape || height >= 370) && (
          <View style={[s.upper, landscape && s.side, { paddingTop: compact ? 4 : height > 720 ? 24 : 12 }]}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Show notifications"
              style={s.clockBox}
              onPress={() => shortcuts('alerts')}
            >
              <Text style={s.date}>{story.date}</Text>
              <Text
                numberOfLines={1}
                adjustsFontSizeToFit
                style={[s.clock, compact && s.compactClock, tiny && { fontSize: 53, lineHeight: 60 }]}
              >
                {story.clock}
              </Text>
            </Pressable>
            {(!tiny || landscape) && <Notifications story={story} unread={unread} launch={launch} />}
          </View>
        )}
        <View
          style={[
            s.lower,
            landscape && { flex: 1 },
            { gap: compact ? 4 : 11, marginTop: tiny ? 2 : compact ? 16 : 26 },
          ]}
        >
          <View style={s.apps}>
            <Launcher app="contacts" count={0} size={size} launch={launch} shortcuts={shortcuts} />
            {icons(false)}
          </View>
          <View style={s.pills}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Search phone"
              onPress={() => launch('search')}
              style={({ pressed }) => [s.search, pressed && s.pressed]}
            >
              <Ionicons size={15} color="white" name="search" />
              <Text style={s.searchText}>Search</Text>
            </Pressable>
            {hasRecents && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Recent apps"
                onPress={() => shortcuts('recent')}
                style={({ pressed }) => [s.search, pressed && s.pressed]}
              >
                <Ionicons size={16} color="white" name="albums-outline" />
                <Text style={s.searchText}>Recents</Text>
              </Pressable>
            )}
          </View>
          <View style={[s.apps, s.dock, { paddingTop: compact ? 8 : 13, paddingBottom: compact ? 8 : 13 }]}>
            <LinearGradient colors={['#dbd5dd30', '#a8acbf1f']} style={StyleSheet.absoluteFill} />
            {icons(true)}
          </View>
        </View>
      </Animated.View>
    </View>
  )
}
const shadow = {
  textShadowColor: 'rgba(0,0,0,.6)',
  textShadowOffset: { width: 0, height: 1 },
  textShadowRadius: 6,
}
const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: ink, ...(Platform.OS === 'web' ? { touchAction: 'none' } : {}) },
  wallpaper: { ...StyleSheet.absoluteFill, width: '100%', height: '100%' },

  home: {
    flex: 1,
    alignItems: 'center',
    width: '100%',
    maxWidth: 460,
    alignSelf: 'center',
    paddingHorizontal: 14,
    paddingBottom: 13,
  },
  horizontal: { flexDirection: 'row', maxWidth: 880, gap: 24 },
  side: { justifyContent: 'center', gap: 25 },
  upper: { flex: 1, width: '100%', alignItems: 'center', justifyContent: 'space-between' },
  lower: { alignItems: 'center', width: '100%' },
  stack: {
    position: 'absolute',
    bottom: -5,
    left: 10,
    right: 10,
    height: 34,
    backgroundColor: '#49464df0',
    borderRadius: 20,
  },
  dock: {
    overflow: 'hidden',
    borderRadius: 29,
    backgroundColor: '#3e37459c',
    borderWidth: 1,
    borderColor: '#ffffff30',
  },
  pills: { flexDirection: 'row', gap: 8, alignItems: 'center', height: 44 },
  overlay: {
    ...StyleSheet.absoluteFill,
    backgroundColor: '#07070b9e',
    alignItems: 'center',
    justifyContent: 'center',
  },
  center: { width: '100%', maxWidth: 480, maxHeight: '96%', flex: 1 },
  alertGroup: { overflow: 'hidden', borderRadius: 20, backgroundColor: '#32343CF2' },
  menu: {
    width: '85%',
    maxWidth: 330,
    maxHeight: '88%',
    borderRadius: 23,
    backgroundColor: '#28272bf7',
    borderWidth: 1,
    borderColor: '#ffffff28',
    overflow: 'hidden',
  },
  menuHeading: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 18,
    paddingVertical: 14,
  },
  heading: { color: 'white', fontSize: 19, fontWeight: '700' },
  quick: {
    flexDirection: 'row',
    gap: 13,
    paddingHorizontal: 18,
    paddingVertical: 11,
    alignItems: 'center',
    justifyContent: 'space-between',
    borderTopWidth: StyleSheet.hairlineWidth,
    borderColor: '#ffffff30',
  },
  menuDetail: { fontSize: 13, color: '#bdbbc6' },
  clockBox: { alignItems: 'center', width: '100%' },
  date: {
    fontSize: 17.5,
    color: '#fff9f3',
    fontWeight: '600',
    letterSpacing: -0.26,
    textAlign: 'center',
    ...shadow,
  },
  clock: {
    color: '#fff8ee',
    fontWeight: '500',
    fontSize: 93,
    lineHeight: 102,
    letterSpacing: -5,
    fontVariant: ['tabular-nums'],
    ...shadow,
  },
  compactClock: { fontSize: 70, lineHeight: 78, letterSpacing: -3 },
  alert: {
    backgroundColor: '#10121b83',
    borderWidth: 1,
    borderColor: '#ffffff35',
    borderRadius: 22,
    width: '100%',
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 13,
    paddingHorizontal: 14,
    gap: 14,

    overflow: 'hidden',
  },
  overlayIcon: { position: 'absolute', bottom: -3, right: -2 },
  alertContent: { flex: 1 },
  alertTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
    marginBottom: 2,
  },
  alertTitle: { color: 'white', fontSize: 15, fontWeight: '700', flexShrink: 1 },
  alertTime: { color: '#C4C8D1', fontSize: 11.5, flexShrink: 1 },
  alertBody: { color: '#F3F3F5', fontSize: 14, lineHeight: 18 },
  apps: { width: '100%', maxWidth: 366, flexWrap: 'wrap', flexDirection: 'row', justifyContent: 'center' },
  icon: { width: '33.3%', alignItems: 'center', gap: 5, paddingVertical: 3 },
  badge: {
    position: 'absolute',
    top: -6,
    right: -8,
    backgroundColor: '#F74044',
    minWidth: 20,
    height: 20,
    paddingHorizontal: 5,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  count: { fontSize: 12, color: 'white', fontWeight: '600' },
  caption: { fontSize: 12, fontWeight: '500', color: 'white', ...shadow },
  search: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 11,
    height: 34,

    borderRadius: 24,
    backgroundColor: '#ffffff24',
    borderWidth: 1,
    borderColor: '#ffffff12',
  },
  searchText: { color: 'white', fontSize: 13, fontWeight: '500' },
  pressed: { opacity: 0.72 },
})
