import { useEffect, useState } from 'react'
import AsyncStorage from '@react-native-async-storage/async-storage'
import { catalog, canPlay, premiere, type Listing } from '../story/catalog'
import { useGame } from './useGame'

const key = 'still-logged-in/last-story/v1'
const products = new Set<string>()

// A story has its own save slot. Only the current title is shared by the
// cover and the library. A future locked title must not open via a saved ID.
export function useLibrary() {
  const [selected, setSelected] = useState<Listing>()
  const listing = selected ?? premiere
  const game = useGame(listing.episode)
  useEffect(() => {
    let live = true
    AsyncStorage.getItem(key)
      .catch(() => null)
      .then((id) => {
        if (live) setSelected(catalog.find((l) => l.episode.id === id && canPlay(l, products)) ?? premiere)
      })
    return () => {
      live = false
    }
  }, [])
  function choose(entry: Listing) {
    if (!canPlay(entry, products)) return
    setSelected(entry)
    void AsyncStorage.setItem(key, entry.episode.id).catch(() => {})
  }
  return { listing, game, choose, ready: !!selected && game.ready }
}
