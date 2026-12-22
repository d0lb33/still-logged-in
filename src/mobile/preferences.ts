import { useCallback, useEffect, useState } from 'react'
import { AppState, Platform } from 'react-native'
import AsyncStorage from '@react-native-async-storage/async-storage'
import * as SplashScreen from 'expo-splash-screen'
import { defaults, readSettings, settingsKey, settingsKeyV1, type Settings } from './settings'

const native = Platform.OS === 'ios' || Platform.OS === 'android'
let writes = Promise.resolve()
if (native) {
  SplashScreen.setOptions({ duration: 240, fade: true })
  void SplashScreen.preventAutoHideAsync().catch(() => {})
}

// Install-wide preferences survive switching stories and resetting progress.
export function usePlayerSettings() {
  const [values, setValues] = useState(defaults)
  const [ready, setReady] = useState(false)
  const [changed, markChanged] = useState(false)
  const [active, setActive] = useState(AppState.currentState !== 'background')
  useEffect(() => {
    let mounted = true
    const sub = AppState.addEventListener('change', (state) => setActive(state === 'active'))
    writes
      .then(() => Promise.all([AsyncStorage.getItem(settingsKey), AsyncStorage.getItem(settingsKeyV1)]))
      .then(([raw, old]) => {
        if (mounted) setValues(readSettings(raw, old))
      })
      .catch(() => {})
      .finally(() => {
        if (mounted) setReady(true)
      })
    return () => {
      mounted = false
      sub.remove()
    }
  }, [])
  useEffect(() => {
    if (!ready || !changed) return
    writes = writes.then(() => AsyncStorage.setItem(settingsKey, JSON.stringify(values))).catch(() => {})
  }, [values, ready, changed])
  const change = useCallback((next: Partial<Settings>) => {
    setValues((prev) => ({ ...prev, ...next }))
    markChanged(true)
  }, [])
  return { settings: values, ready, active, change }
}

export function useLaunchScreen(ready: boolean) {
  useEffect(() => {
    if (native && ready) void SplashScreen.hideAsync().catch(() => {})
  }, [ready])
}
