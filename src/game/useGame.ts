import AsyncStorage from '@react-native-async-storage/async-storage'
import { useCallback, useEffect, useRef, useState } from 'react'
import type { Story } from '../model'
import { Platform } from 'react-native'
import { newGame, step, type Action, type GameState } from './engine'
import { createSaveStore } from './saveStore'

const saves = createSaveStore(AsyncStorage, Platform.OS !== 'web')
export const readProgress = saves.read
const warning = 'Progress is only available for this session.'
type Session = { story: Story; state: GameState; writable: boolean }

export function useGame(story: Story) {
  const [session, setSession] = useState<Session | null>(null)
  const [storageError, setStorageError] = useState<string | null>(null)
  const lastSaved = useRef<GameState | null>(null)

  useEffect(() => {
    let active = true
    saves
      .read(story)
      .then((state) => {
        if (!active) return
        lastSaved.current = state
        setSession({ story, state, writable: true })
        setStorageError(null)
      })
      .catch(() => {
        if (!active) return
        // Do not overwrite an existing game if the first read failed.
        setSession({ story, state: newGame(), writable: false })
        setStorageError(warning)
      })
    return () => {
      active = false
    }
  }, [story])

  useEffect(() => {
    if (!session?.writable || session.story !== story || session.state === lastSaved.current) return
    const { state } = session
    let active = true
    saves
      .write(story.id, state)
      .then(() => {
        if (active) {
          lastSaved.current = state
          setStorageError(null)
        }
      })
      .catch(() => {
        if (active) setStorageError(warning)
      })
    return () => {
      active = false
    }
  }, [session, story])

  const dispatch = useCallback(
    (action: Action) => {
      setSession((previous) => {
        if (!previous || previous.story !== story) return previous
        const state = step(story, previous.state, action)
        return state === previous.state ? previous : { ...previous, state }
      })
    },
    [story],
  )

  return {
    ready: session?.story === story,
    state: session?.story === story ? session.state : newGame(),
    storageError,
    start: useCallback(() => dispatch({ type: 'start' }), [dispatch]),
    reset: useCallback(() => dispatch({ type: 'reset' }), [dispatch]),
    markRead: useCallback((id: string) => dispatch({ type: 'read', id }), [dispatch]),
    togglePin: useCallback((id: string) => dispatch({ type: 'pin', id }), [dispatch]),
    finish: useCallback((index: number) => dispatch({ type: 'finish', index }), [dispatch]),
    dispatch,
  }
}
