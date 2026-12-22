import { grabber, grabArea, useSheetDrag } from './useSheetDrag'
import { useRoom } from './useRoom'
import { useEffect, useMemo, useRef, useState } from 'react'
import Ionicons from '@expo/vector-icons/Ionicons'
import { Animated, Keyboard, PanResponder, Pressable, StyleSheet, Text, View } from 'react-native'
import { Phone } from '../phone'
import { Board, type useGame } from '../game'
import { Theory } from './Theory'
import { Guide } from './Guide'
import { Enter } from '../motion'
import { useCue } from '../sound'
import { nightShift } from '../story'
import { premiere, type Listing } from '../story/catalog'
import { c, Logo, Round, s, touch } from './common'

export function Investigation({
  listing,
  game,
  board,
  setBoard,
  menu,
  menuOpen,
  accuse,
  viewReel,
  initialReel,
}: {
  listing: Listing
  game: ReturnType<typeof useGame>
  board: boolean
  setBoard: (show: boolean) => void
  menu: () => void
  menuOpen: boolean
  accuse: () => void
  viewReel: () => void
  initialReel: boolean
}) {
  const original = listing === premiere
  const story = listing.episode
  const { width, height, wide, desk, gap, margin, phoneWidth } = useRoom()
  const [target, aim] = useState<{ id: string; nonce: number }>()

  const [guide, showGuide] = useState<'Help' | 'People' | 'Reel' | null>(initialReel ? 'Reel' : null)
  const cue = useCue()
  const serial = useRef(0)
  const { solved, pins, readIds, revealing } = game.state
  const question = story.questions[solved]
  const found = original ? nightShift.ids.filter((id) => readIds.includes(id)).length : 0
  const firstStep = !readIds.length
  const reelReady = found === 3 && !game.state.projected
  const previousFound = useRef(found)
  const [notice, notify] = useState(false)
  useEffect(() => {
    if (found <= previousFound.current) return
    previousFound.current = found
    notify(true)
    cue('notify')
    const t = setTimeout(() => notify(false), 3200)
    return () => clearTimeout(t)
  }, [found])
  const previous = useRef(solved)
  useEffect(() => {
    if (previous.current !== solved) {
      previous.current = solved
      cue('message')
    }
  }, [solved, cue])
  const needsHelp =
    !!question &&
    !revealing &&
    !game.state.hints &&
    (game.state.failed || (!pins.length && readIds.length >= 4))
  const guideButton = (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Case guide"
      onPress={() => showGuide('Help')}
      style={(p) => [
        s.center,
        s.row,
        {
          gap: 6,
          height: 44,
          borderRadius: 22,
          borderWidth: 1,
          borderColor: needsHelp ? c.accent : c.line,
          paddingHorizontal: wide ? 15 : 10,
          backgroundColor: '#18121CA0',
        },
        touch(p),
      ]}
    >
      <Ionicons name="compass-outline" color={c.accent} size={21} />
      {(wide || width >= 350) && (
        <Text style={{ color: c.paper, fontWeight: '600', fontSize: 14 }}>
          {needsHelp ? 'Help?' : 'Guide'}
        </Text>
      )}
    </Pressable>
  )
  const inspect = (id: string) => {
    aim({ id, nonce: ++serial.current })
    setBoard(false)
  }
  const onPhone = () => {
    setBoard(false)
  }
  const sheet = useSheetDrag(onPhone, !wide && board)
  const openBoard = () => {
    cue('open')
    setBoard(true)
  }
  const drawer = useMemo(
    () =>
      PanResponder.create({
        onMoveShouldSetPanResponderCapture: (_, { dx, dy }) => dy < -10 && -dy > Math.abs(dx),
        onPanResponderRelease: (_, { dy, vy }) => {
          if (dy < -54 || (dy < -21 && vy < -0.6)) openBoard()
        },
      }),
    [cue, setBoard],
  )
  useEffect(() => {
    if (!wide && board) Keyboard.dismiss()
  }, [wide, board])
  return (
    <View
      style={[s.flex, wide && g.desk, wide && { paddingHorizontal: margin, paddingVertical: desk ? 18 : 7 }]}
    >
      {wide && (
        <View style={[s.between, { paddingBottom: desk ? 14 : 5 }]}>
          <Logo />
          <View style={[s.row, s.flex, { justifyContent: 'flex-end' }]}>
            {original ? (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Lost film"
                onPress={() => showGuide('Reel')}
                style={(p) => [s.row, { gap: 7, minHeight: 44, paddingHorizontal: 9 }, touch(p)]}
              >
                <Ionicons name="film-outline" size={18} color={reelReady ? c.accent : c.quiet} />
                <Text style={{ color: reelReady ? c.accent : c.paper, fontSize: 14 }}>
                  {game.state.projected
                    ? 'Film restored'
                    : reelReady
                      ? 'Focus film'
                      : 'Lost film  ·  ' + found + '/3'}
                </Text>
              </Pressable>
            ) : (
              <Text style={[s.detail, { color: listing.accent, marginRight: 8 }]}>{story.title}</Text>
            )}
            {guideButton}
          </View>
          <Round label="Story menu" icon="menu" onPress={menu} />
        </View>
      )}
      <View style={[s.flex, wide && { flexDirection: 'row', gap }]}>
        <View
          style={[
            s.flex,
            wide && g.bezel,
            wide &&
              !desk && {
                width: phoneWidth,
                maxWidth: phoneWidth,
                flex: 0,
                flexBasis: phoneWidth,
                borderWidth: 1,
                borderRadius: 23,
              },
            !wide && board && { display: 'none' },
          ]}
        >
          <Phone
            onTouchStart={wide ? () => setBoard(false) : undefined}
            story={story}
            solved={solved}
            pins={pins}
            readIds={readIds}
            onRead={game.markRead}
            onPin={(id) => {
              cue(pins.includes(id) ? 'unpin' : 'pin')
              game.togglePin(id)
            }}
            onMenu={menu}
            target={target}
            active={!guide && !menuOpen && (wide || !board)}
          />
          {notice && !guide && !menuOpen && (
            <Enter key={found} y={-8} style={{ position: 'absolute', top: 1, alignSelf: 'center' }}>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="See lost film progress"
                onPress={() => {
                  notify(false)
                  showGuide('Reel')
                }}
                style={(p) => [
                  s.row,
                  {
                    borderRadius: 26,
                    paddingHorizontal: 10,
                    minHeight: 30,
                    gap: 5,
                    borderWidth: 1,
                    borderColor: '#E0F35A77',
                    backgroundColor: c.ink,
                  },
                  touch(p),
                ]}
              >
                <Ionicons name="film-outline" color={c.accent} size={15} />
                <Text
                  style={{ color: c.paper, fontSize: 12, fontWeight: '600' }}
                  accessibilityLiveRegion="polite"
                >
                  {reelReady ? 'Focus film' : 'Lost film  ·  ' + found + '/3'}
                </Text>
                <Ionicons name="arrow-forward" color={c.accent} size={16} />
              </Pressable>
            </Enter>
          )}
        </View>
        {(wide || board || game.state.reconstructing) && (
          <Enter
            y={wide ? 0 : 52}
            x={wide ? 16 : 0}
            duration={275}
            style={[
              s.flex,
              wide && g.panel,
              wide && !desk && { paddingHorizontal: 0, paddingTop: 0, borderRadius: 21 },
              !wide && !board && { display: 'none' },
            ]}
          >
            <Animated.View style={[s.flex, sheet.style]}>
              <View
                {...sheet.handlers}
                style={[s.between, !wide && grabArea, { paddingHorizontal: 14, paddingVertical: 6 }]}
              >
                {!wide && <View style={grabber} />}
                {!wide && <Round label="Return to phone" icon="arrow-back" onPress={onPhone} />}
                <View style={[s.row, { gap: 7 }]}>
                  <Ionicons name="git-network-outline" size={18} color={c.accent} />
                  <Text style={{ fontSize: 16, color: c.paper, fontWeight: '600' }}>Evidence board</Text>
                </View>
                {wide ? <Text style={s.detail}>{pins.length} pinned</Text> : guideButton}
              </View>
              <View
                style={s.flex}
                onPointerDown={wide ? () => setBoard(true) : undefined}
                onTouchStart={wide ? () => setBoard(true) : undefined}
              >
                <Board
                  story={story}
                  game={game}
                  onInspect={inspect}
                  onPhone={onPhone}
                  onAccuse={accuse}
                  alongsidePhone={wide}
                />
              </View>
            </Animated.View>
          </Enter>
        )}
        {original && solved === 3 && !revealing && game.state.theory === null && !menuOpen && (
          <Theory
            readIds={readIds}
            onRead={game.markRead}
            done={(id, record) => {
              game.dispatch({ type: 'theory', id })
              if (record) inspect(record)
            }}
          />
        )}
        {guide && (
          <Guide
            listing={listing}
            viewEnding={viewReel}
            initial={guide}
            inspect={inspect}
            close={() => showGuide(null)}
            board={() => setBoard(true)}
            game={game}
          />
        )}
        {!wide && !board && (
          <View {...drawer.panHandlers} style={[g.toolbar, grabArea, height < 460 && { minHeight: 44 }]}>
            <Round label="Story menu" icon="menu" onPress={menu} />
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Evidence board"
              onPress={openBoard}
              style={(p) => [s.row, s.flex, { minHeight: 44 }, touch(p)]}
            >
              <Enter key={pins.length} y={4} style={s.flex}>
                <Text numberOfLines={1} style={[s.eyebrow, { fontSize: 10, letterSpacing: 1.3 }]}>
                  Board · {pins.length}
                </Text>
                <Text
                  numberOfLines={1}
                  style={{ fontSize: 14, color: c.paper, marginTop: 0, fontWeight: '500' }}
                >
                  {game.state.reconstructing
                    ? 'Reconstruct evidence'
                    : revealing
                      ? 'Review deduction'
                      : firstStep
                        ? 'Your first lead'
                        : (question?.title ??
                          (game.state.ending !== null
                            ? 'View ending'
                            : original
                              ? 'Name the killer'
                              : 'Final question'))}
                </Text>
              </Enter>
              <Ionicons name="chevron-up" size={21} color={c.accent} />
            </Pressable>
            {found > 0 ? (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Lost film"
                onPress={() => showGuide('Reel')}
                style={(p) => [s.center, { width: 44, height: 44, gap: 2 }, touch(p)]}
              >
                <Ionicons
                  name={game.state.projected ? 'film' : 'film-outline'}
                  color={reelReady ? c.accent : c.quiet}
                  size={19}
                />
                <Text style={{ fontSize: 11, fontWeight: '600', color: reelReady ? c.accent : c.quiet }}>
                  {game.state.projected ? 'Ready' : found + '/3'}
                </Text>
              </Pressable>
            ) : null}
            {guideButton}
          </View>
        )}
      </View>
    </View>
  )
}
const g = StyleSheet.create({
  desk: {
    alignSelf: 'center',
    width: '100%',
    maxWidth: 1150,
    maxHeight: 1020,
    paddingHorizontal: 32,
    paddingVertical: 18,
    marginVertical: 'auto',
  },
  bezel: {
    maxWidth: 445,
    borderRadius: 34,
    borderWidth: 4,
    borderColor: '#534752',
    overflow: 'hidden',
    backgroundColor: '#101318',
  },
  panel: {
    borderRadius: 24,
    backgroundColor: c.ink,
    borderWidth: 1,
    borderColor: c.line,
    paddingTop: 6,
    paddingHorizontal: 6,
    overflow: 'hidden',
  },
  toolbar: {
    minHeight: 48,
    borderTopWidth: 1,
    borderColor: c.line,
    flexDirection: 'row',
    paddingHorizontal: 10,
    gap: 8,
    alignItems: 'center',
    backgroundColor: c.ink,
  },
})
