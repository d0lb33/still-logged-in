import { useWindowDimensions } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { caseLayout } from './layout'

export function useRoom() {
  const { width, height } = useWindowDimensions()
  return caseLayout(width, height, useSafeAreaInsets())
}
